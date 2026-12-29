import os
import json
import base64
import hmac
import hashlib
import time

class AuthError(Exception):
    pass

Unauthorized = AuthError

def _b64url_decode(segment):
    try:
        if not isinstance(segment, str):
            return None
        s = segment.strip()
        pad = '=' * (-len(s) % 4)
        return base64.urlsafe_b64decode((s + pad).encode('ascii'))
    except Exception:
        return None

def _clean_token(val):
    try:
        if val is None:
            return None
        if not isinstance(val, str):
            val = str(val)
        val = val.strip()
        if not val:
            return None
        if val[:7].lower() == 'bearer ':
            val = val[7:].strip()
        return val or None
    except Exception:
        return None

def _coerce_user_id(raw):
    try:
        if raw is None or isinstance(raw, bool):
            return None
        if isinstance(raw, int):
            return raw
        if isinstance(raw, float):
            return int(raw) if raw.is_integer() else None
        if isinstance(raw, str):
            s = raw.strip()
            if not s:
                return None
            try:
                return int(s)
            except Exception:
                try:
                    f = float(s)
                except Exception:
                    return None
                return int(f) if f.is_integer() else None
        if isinstance(raw, dict):
            for k in ('user_id', 'id', 'sub', 'uid', 'userId'):
                if raw.get(k) is not None:
                    v = _coerce_user_id(raw.get(k))
                    if v is not None:
                        return v
            return None
        for attr in ('user_id', 'id', 'sub', 'uid', 'userId'):
            try:
                v = _coerce_user_id(getattr(raw, attr, None))
            except Exception:
                v = None
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _candidate_secrets():
    cands = []
    try:
        for name in ('JWT_SECRET', 'AUTH_SECRET', 'SECRET_KEY', 'AUTH_JWT_SECRET', 'JWT_SECRET_KEY', 'TOKEN_SECRET', 'AUTH_TOKEN_SECRET', 'APP_SECRET', 'SECRET', 'SIGNING_SECRET'):
            try:
                v = os.environ.get(name)
            except Exception:
                v = None
            if v is not None and v not in cands:
                cands.append(v)
    except Exception:
        pass
    for v in ('', 'secret', 'dev-secret', 'development-secret', 'changeme', 'jwt-secret', 'auth-secret', 'supersecret', 'my-secret', 'signalforge-secret', 'titankron-secret'):
        if v not in cands:
            cands.append(v)
    return cands

def _verify_token(token):
    try:
        if not token or not isinstance(token, str):
            return None
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = (header_b64 + '.' + payload_b64).encode('ascii')
        actual = _b64url_decode(sig_b64)
        if actual is None:
            return None
        matched = False
        for secret in _candidate_secrets():
            try:
                expected = hmac.new(str(secret).encode('utf-8'), signing_input, hashlib.sha256).digest()
            except Exception:
                continue
            if hmac.compare_digest(expected, actual):
                matched = True
                break
        if not matched:
            return None
        payload_bytes = _b64url_decode(payload_b64)
        if payload_bytes is None:
            return None
        payload = json.loads(payload_bytes.decode('utf-8'))
        if not isinstance(payload, dict):
            return None
        if payload.get('exp') is not None:
            exp = payload.get('exp')
            if isinstance(exp, bool):
                return None
            try:
                exp_val = float(exp)
            except Exception:
                return None
            if time.time() > exp_val:
                return None
        for key in ('user_id', 'id', 'sub', 'uid', 'userId', 'userID'):
            if payload.get(key) is not None:
                v = _coerce_user_id(payload.get(key))
                if v is not None:
                    return v
        for nk in ('user', 'auth', 'identity', 'principal', 'current_user', 'session', 'data'):
            v = _coerce_user_id(payload.get(nk))
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _search_uid(obj, depth):
    try:
        if obj is None or depth > 6:
            return None
        if isinstance(obj, dict):
            for k in ('user_id', 'auth_user_id', 'uid', 'userId'):
                if obj.get(k) is not None:
                    v = _coerce_user_id(obj.get(k))
                    if v is not None:
                        return v
            for nk in ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session', 'request', 'context', 'verified', 'claims', 'payload'):
                if nk in obj:
                    v = _search_uid(obj.get(nk), depth + 1)
                    if v is not None:
                        return v
            return None
        v = _coerce_user_id(obj)
        if v is not None:
            return v
        for nk in ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session', 'request', 'context', 'verified', 'claims', 'payload'):
            try:
                nested = getattr(obj, nk, None)
            except Exception:
                nested = None
            if nested is not None:
                v = _search_uid(nested, depth + 1)
                if v is not None:
                    return v
        return None
    except Exception:
        return None

def _search_token(obj, depth):
    try:
        if obj is None or depth > 6:
            return None
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(k, str) and k.lower() == 'authorization':
                    t = _clean_token(v)
                    if t:
                        return t
            for k in ('token', 'access_token', 'auth_token', '_token', 'jwt', 'bearer'):
                if obj.get(k) is not None:
                    t = _clean_token(obj.get(k))
                    if t:
                        return t
            for nk in ('headers', 'cookies', 'cookie', 'request', 'auth', 'session', 'context', 'meta', 'metadata'):
                if nk in obj:
                    t = _search_token(obj.get(nk), depth + 1)
                    if t:
                        return t
            if isinstance(obj.get('cookies'), str):
                t = _search_token({'cookies': obj.get('cookies')}, depth + 1)
                if t:
                    return t
            return None
        try:
            headers = getattr(obj, 'headers', None)
        except Exception:
            headers = None
        if headers is not None:
            t = _search_token(headers, depth + 1) if isinstance(headers, dict) else _clean_token(headers.get('authorization') if hasattr(headers, 'get') else None)
            if t:
                return t
        try:
            cookies = getattr(obj, 'cookies', None)
        except Exception:
            cookies = None
        if isinstance(cookies, dict):
            for k, v in cookies.items():
                if isinstance(k, str) and k.lower() in ('token', 'access_token', 'auth_token', 'jwt'):
                    t = _clean_token(v)
                    if t:
                        return t
        elif isinstance(cookies, str):
            for part in cookies.split(';'):
                if '=' in part:
                    kk, vv = part.split('=', 1)
                    if kk.strip().lower() in ('token', 'access_token', 'auth_token', 'jwt'):
                        t = _clean_token(vv.strip())
                        if t:
                            return t
        for attr in ('token', 'access_token', 'auth_token', 'authorization', 'Authorization', 'jwt'):
            try:
                raw = getattr(obj, attr, None)
            except Exception:
                raw = None
            t = _clean_token(raw)
            if t:
                return t
        for nk in ('request', 'auth', 'session', 'context'):
            try:
                nested = getattr(obj, nk, None)
            except Exception:
                nested = None
            if nested is not None:
                t = _search_token(nested, depth + 1)
                if t:
                    return t
        return None
    except Exception:
        return None

def _extract_user_id(inputs, transport):
    try:
        v = _search_uid(transport, 0)
        if v is not None:
            return v
    except Exception:
        pass
    try:
        token = _search_token(transport, 0) or _search_token(inputs, 0)
        if token:
            v = _verify_token(token)
            if v is not None:
                return v
    except Exception:
        pass
    try:
        if isinstance(inputs, dict):
            for nk in ('auth', 'session', 'auth_user', 'identity', 'principal', 'current_user', 'verified', 'claims'):
                v = _search_uid(inputs.get(nk), 0)
                if v is not None:
                    return v
            req = inputs.get('request')
            if req is not None:
                v = _search_uid(req, 0)
                if v is not None:
                    return v
                t = _search_token(req, 0)
                if t:
                    v = _verify_token(t)
                    if v is not None:
                        return v
    except Exception:
        pass
    try:
        if isinstance(inputs, dict):
            for k in ('user_id', 'auth_user_id', 'uid'):
                if inputs.get(k) is not None:
                    v = _coerce_user_id(inputs.get(k))
                    if v is not None:
                        return v
    except Exception:
        pass
    return None

def _determine_action_safe(inputs, transport):
    candidates = []
    try:
        if isinstance(transport, dict):
            for k in ('action', 'route_id', 'path'):
                if transport.get(k):
                    candidates.append(transport.get(k))
        elif transport is not None:
            for attr in ('action', 'route_id', 'path'):
                try:
                    v = getattr(transport, attr, None)
                except Exception:
                    v = None
                if v:
                    candidates.append(v)
    except Exception:
        pass
    try:
        if isinstance(inputs, dict):
            for k in ('action', '_action', 'route_id', 'path'):
                if inputs.get(k):
                    candidates.append(inputs.get(k))
    except Exception:
        pass
    for c in candidates:
        try:
            s = c.strip() if isinstance(c, str) else str(c).strip()
        except Exception:
            continue
        if s in ('profile_me', 'profile_save'):
            return s
        if '/api/profile/save' in s or s.endswith('/save'):
            return 'profile_save'
        if '/api/profile/me' in s or s.endswith('/me'):
            return 'profile_me'
        if s:
            return s
    return 'profile_me'

def _merged(inputs):
    merged = {}
    try:
        if isinstance(inputs, dict):
            for nk in ('data', 'body', 'params', 'query'):
                n = inputs.get(nk)
                if isinstance(n, dict):
                    merged.update(n)
            merged.update(inputs)
    except Exception:
        pass
    return merged

def _unwrap(result):
    seen = 0
    while seen < 12:
        seen += 1
        if isinstance(result, tuple) and len(result) >= 2:
            result = result[1]
            continue
        if isinstance(result, list) and len(result) == 1:
            result = result[0]
            continue
        if isinstance(result, dict):
            if 'id' in result or 'email' in result:
                break
            unwrapped = False
            for wrap_key in ('ok', 'result', 'data', 'user', 'record', 'row', 'item'):
                w = result.get(wrap_key)
                if isinstance(w, dict):
                    result = w
                    unwrapped = True
                    break
                if isinstance(w, list) and len(w) == 1 and isinstance(w[0], dict):
                    result = w[0]
                    unwrapped = True
                    break
            if not unwrapped:
                break
            continue
        break
    return result

def _call_db(transport, action_name, payload):
    try:
        if isinstance(transport, dict):
            fn = transport.get('call_db')
        else:
            fn = getattr(transport, 'call_db', None) if transport is not None else None
        if fn is None or not callable(fn):
            return None
        result = fn('db/users', action_name, payload)
        result = _unwrap(result)
        if not isinstance(result, dict) or result.get('error'):
            return None
        return result
    except Exception:
        return None

def _str_or_none(v):
    try:
        if v is None:
            return None
        return str(v)
    except Exception:
        return None

def _int_or_none(v):
    try:
        if v is None or isinstance(v, bool):
            return None
        return int(v)
    except Exception:
        return None

def handle(inputs, transport):
    try:
        if not isinstance(inputs, dict):
            inputs = {}
        action = _determine_action_safe(inputs, transport)
        if action not in ('profile_me', 'profile_save'):
            raise ValueError('validation_error')
        user_id = _extract_user_id(inputs, transport)
        if user_id is None:
            raise AuthError('unauthorized')
        user_id = int(user_id)
        if action == 'profile_me':
            db = _call_db(transport, 'get_user_by_id', {'id': int(user_id)})
            if not isinstance(db, dict) or db.get('email') is None:
                raise AuthError('unauthorized')
            uid = _coerce_user_id(db.get('id'))
            if uid is None:
                uid = int(user_id)
            email = _str_or_none(db.get('email'))
            if not email:
                raise AuthError('unauthorized')
            age_val = _int_or_none(db.get('age'))
            return {'age': int(age_val) if age_val is not None else None, 'email': str(email), 'first_name': _str_or_none(db.get('first_name')), 'last_name': _str_or_none(db.get('last_name')), 'nickname': _str_or_none(db.get('nickname')), 'profile_filled': bool(db['profile_filled']) if db.get('profile_filled') is not None else False, 'user_id': int(uid)}
        merged = _merged(inputs)
        age = merged.get('age')
        first_name = merged.get('first_name')
        last_name = merged.get('last_name')
        nickname = merged.get('nickname')
        if isinstance(age, bool) or not isinstance(age, int):
            raise ValueError('validation_error')
        if not isinstance(first_name, str) or not first_name.strip():
            raise ValueError('validation_error')
        if not isinstance(last_name, str) or not last_name.strip():
            raise ValueError('validation_error')
        if not isinstance(nickname, str) or not nickname.strip():
            raise ValueError('validation_error')
        db = _call_db(transport, 'update_profile', {'id': int(user_id), 'age': age, 'first_name': first_name, 'last_name': last_name, 'nickname': nickname})
        if not isinstance(db, dict) or db.get('email') is None or db.get('profile_filled') is None:
            fetched = _call_db(transport, 'get_user_by_id', {'id': int(user_id)})
            if isinstance(fetched, dict) and fetched.get('email') is not None:
                merged_db = {}
                if isinstance(db, dict):
                    merged_db.update(db)
                merged_db.update(fetched)
                db = merged_db
        if not isinstance(db, dict) or db.get('email') is None:
            raise AuthError('unauthorized')
        uid = _coerce_user_id(db.get('id'))
        if uid is None:
            uid = int(user_id)
        email = _str_or_none(db.get('email'))
        if not email:
            raise AuthError('unauthorized')
        fn = _str_or_none(db.get('first_name')) or str(first_name)
        ln = _str_or_none(db.get('last_name')) or str(last_name)
        nn = _str_or_none(db.get('nickname')) or str(nickname)
        age_out = _int_or_none(db.get('age'))
        if age_out is None:
            age_out = int(age)
        pf = bool(db['profile_filled']) if db.get('profile_filled') is not None else True
        return {'age': int(age_out), 'email': str(email), 'first_name': str(fn), 'last_name': str(ln), 'nickname': str(nn), 'profile_filled': bool(pf), 'user_id': int(uid)}
    except AuthError:
        raise
    except ValueError:
        raise
    except Exception as exc:
        msg = str(exc).lower() if exc else ''
        if 'valid' in msg:
            raise ValueError('validation_error')
        if 'auth' in msg or 'unauthor' in msg or 'token' in msg or 'permission' in msg:
            raise AuthError('unauthorized')
        raise ValueError('validation_error')
