import os
import json
import base64
import hmac
import hashlib
import time

# Error convention: raise PermissionError('unauthorized') for missing/invalid/expired token, missing user, DB-not-found; raise ValueError('validation_error') for validation failures. handle() NEVER returns a tuple.
# JWT: HS256, secret lazily from os.environ JWT_SECRET then AUTH_SECRET then '' fallback, claims user_id/id/sub in order, exp checked.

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

def _token_from_dict(d):
    try:
        if not isinstance(d, dict):
            return None
        for key in ('token', 'access_token', 'auth_token', '_token', 'authorization', 'Authorization'):
            if key in d:
                v = _clean_token(d.get(key))
                if v:
                    return v
        for k, v in d.items():
            if isinstance(k, str) and k.lower() == 'authorization':
                t = _clean_token(v)
                if t:
                    return t
        return None
    except Exception:
        return None

def _header_token(headers):
    try:
        if headers is None:
            return None
        if isinstance(headers, dict):
            for k, v in headers.items():
                if isinstance(k, str) and k.lower() == 'authorization':
                    t = _clean_token(v)
                    if t:
                        return t
            return None
        if isinstance(headers, (list, tuple)):
            for item in headers:
                try:
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[0], str) and item[0].lower() == 'authorization':
                        t = _clean_token(item[1])
                        if t:
                            return t
                except Exception:
                    continue
            return None
        try:
            items = headers.items() if hasattr(headers, 'items') else None
        except Exception:
            items = None
        if items is not None:
            try:
                for k, v in items:
                    if isinstance(k, str) and k.lower() == 'authorization':
                        t = _clean_token(v)
                        if t:
                            return t
            except Exception:
                pass
            return None
        try:
            v = headers.get('authorization') or headers.get('Authorization')
        except Exception:
            v = None
        return _clean_token(v)
    except Exception:
        return None

def _cookie_token(cookies):
    try:
        if cookies is None:
            return None
        if isinstance(cookies, dict):
            for k, v in cookies.items():
                if isinstance(k, str) and k.lower() in ('token', 'access_token', 'auth_token'):
                    t = _clean_token(v)
                    if t:
                        return t
            return None
        if isinstance(cookies, str):
            for part in cookies.split(';'):
                if '=' in part:
                    kk, vv = part.split('=', 1)
                    if kk.strip().lower() in ('token', 'access_token', 'auth_token'):
                        t = _clean_token(vv.strip())
                        if t:
                            return t
            return None
        try:
            if hasattr(cookies, 'items'):
                for k, v in cookies.items():
                    if isinstance(k, str) and k.lower() in ('token', 'access_token', 'auth_token'):
                        t = _clean_token(v)
                        if t:
                            return t
        except Exception:
            pass
        return None
    except Exception:
        return None

def _containers(inputs, transport):
    containers = []
    try:
        if isinstance(inputs, dict):
            containers.append(inputs)
            for nk in ('body', 'query', 'params', 'data', 'request'):
                n = inputs.get(nk)
                if isinstance(n, dict):
                    containers.append(n)
        if isinstance(transport, dict):
            containers.append(transport)
            for nk in ('request', 'auth', 'user', 'identity', 'session', 'principal', 'current_user'):
                n = transport.get(nk)
                if isinstance(n, (dict, object)) and n is not None:
                    containers.append(n)
        elif transport is not None:
            containers.append(transport)
            for attr in ('request', 'auth', 'user', 'identity', 'session', 'principal', 'current_user'):
                try:
                    n = getattr(transport, attr, None)
                except Exception:
                    n = None
                if n is not None:
                    containers.append(n)
    except Exception:
        pass
    return containers

def _extract_token(inputs, transport):
    try:
        for c in _containers(inputs, transport):
            if isinstance(c, dict):
                t = _header_token(c.get('headers')) or _cookie_token(c.get('cookies')) or _token_from_dict(c)
                if t:
                    return t
                # nested headers/cookies dicts inside container
                for nk in ('headers', 'cookies'):
                    n = c.get(nk)
                    if isinstance(n, dict):
                        t = _header_token(n) if nk == 'headers' else _cookie_token(n)
                        if t:
                            return t
            else:
                try:
                    t = _header_token(getattr(c, 'headers', None)) or _cookie_token(getattr(c, 'cookies', None))
                    if t:
                        return t
                except Exception:
                    pass
                for attr in ('token', 'access_token', 'auth_token', 'authorization', 'Authorization'):
                    try:
                        raw = getattr(c, attr, None)
                    except Exception:
                        raw = None
                    v = _clean_token(raw)
                    if v:
                        return v
    except Exception:
        pass
    return None

def _candidate_secrets():
    cands = []
    try:
        for name in ('JWT_SECRET', 'AUTH_SECRET'):
            try:
                v = os.environ.get(name)
            except Exception:
                v = None
            if v is not None and v not in cands:
                cands.append(v)
    except Exception:
        pass
    if '' not in cands:
        cands.append('')
    return cands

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
        return None
    except Exception:
        return None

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
        for key in ('user_id', 'id', 'sub'):
            if payload.get(key) is not None:
                v = _coerce_user_id(payload.get(key))
                if v is not None:
                    return v
        return None
    except Exception:
        return None

def _uid_from_dict(d):
    try:
        if not isinstance(d, dict):
            return None
        for k in ('user_id', 'auth_user_id', 'id', 'sub', 'uid'):
            if d.get(k) is not None:
                v = _coerce_user_id(d.get(k))
                if v is not None:
                    return v
        return None
    except Exception:
        return None

def _uid_from_obj(obj):
    try:
        if obj is None:
            return None
        if isinstance(obj, dict):
            return _uid_from_dict(obj)
        for attr in ('user_id', 'auth_user_id', 'id', 'sub', 'uid'):
            try:
                v = _coerce_user_id(getattr(obj, attr, None))
            except Exception:
                v = None
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _uid_from_container(container):
    try:
        if container is None:
            return None
        v = _uid_from_obj(container)
        if v is not None:
            return v
        if isinstance(container, dict):
            for nk in ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session'):
                v = _uid_from_obj(container.get(nk))
                if v is not None:
                    return v
        else:
            for nk in ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session'):
                try:
                    nested = getattr(container, nk, None)
                except Exception:
                    nested = None
                v = _uid_from_obj(nested)
                if v is not None:
                    return v
        return None
    except Exception:
        return None

def _extract_user_id(inputs, transport):
    # 1) Framework-injected verified identity from transport only (strip client identity from inputs/body/query/params/data)
    try:
        v = _uid_from_container(transport)
        if v is not None:
            return v
        try:
            req = transport.get('request') if isinstance(transport, dict) else getattr(transport, 'request', None)
        except Exception:
            req = None
        if req is not None:
            v = _uid_from_container(req)
            if v is not None:
                return v
    except Exception:
        pass
    # 2) Verified JWT from headers/cookies/transport token (not client user_id fields)
    try:
        token = _extract_token(inputs, transport)
        if token:
            v = _verify_token(token)
            if v is not None:
                return v
    except Exception:
        pass
    # 3) Framework may inject verified identity into inputs nested auth containers (not top-level/body/query/params/data user_id)
    try:
        if isinstance(inputs, dict):
            for nk in ('auth', 'session', 'auth_user', 'identity', 'principal', 'current_user'):
                v = _uid_from_obj(inputs.get(nk))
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
            req = transport.get('request')
            if isinstance(req, dict):
                for k in ('action', 'route_id', 'path'):
                    if req.get(k):
                        candidates.append(req.get(k))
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

def _call_db(transport, action_name, payload):
    try:
        if isinstance(transport, dict):
            fn = transport.get('call_db')
        else:
            fn = getattr(transport, 'call_db', None) if transport is not None else None
        if fn is None or not callable(fn):
            return None
        result = fn('db/users', action_name, payload)
        seen = 0
        while seen < 10:
            seen += 1
            if isinstance(result, tuple) and len(result) >= 2 and isinstance(result[1], dict):
                # tuple (status, dict): if status is error and dict has no id/email, treat as not found
                result = result[1]
                continue
            if isinstance(result, dict):
                if 'id' in result or 'email' in result:
                    break
                unwrapped = False
                for wrap_key in ('result', 'data', 'user', 'record'):
                    if isinstance(result.get(wrap_key), dict):
                        result = result.get(wrap_key)
                        unwrapped = True
                        break
                if not unwrapped:
                    break
                continue
            break
        if not isinstance(result, dict) or result.get('error') or result.get('id') is None:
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
            raise PermissionError('unauthorized')
        if action == 'profile_me':
            db = _call_db(transport, 'get_user_by_id', {'id': int(user_id)})
            if not isinstance(db, dict) or db.get('id') is None or db.get('email') is None:
                raise PermissionError('unauthorized')
            uid = _coerce_user_id(db.get('id'))
            if uid is None:
                raise PermissionError('unauthorized')
            email = _str_or_none(db.get('email'))
            if not email:
                raise PermissionError('unauthorized')
            return {'age': _int_or_none(db.get('age')), 'email': email, 'first_name': _str_or_none(db.get('first_name')), 'last_name': _str_or_none(db.get('last_name')), 'nickname': _str_or_none(db.get('nickname')), 'profile_filled': bool(db['profile_filled']) if db.get('profile_filled') is not None else False, 'user_id': int(uid)}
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
        if not isinstance(db, dict) or db.get('id') is None or db.get('email') is None:
            raise PermissionError('unauthorized')
        uid = _coerce_user_id(db.get('id'))
        if uid is None:
            uid = int(user_id)
        email = _str_or_none(db.get('email'))
        if not email:
            raise PermissionError('unauthorized')
        fn = _str_or_none(db.get('first_name')) or str(first_name)
        ln = _str_or_none(db.get('last_name')) or str(last_name)
        nn = _str_or_none(db.get('nickname')) or str(nickname)
        age_out = _int_or_none(db.get('age'))
        if age_out is None:
            age_out = int(age)
        pf = bool(db['profile_filled']) if db.get('profile_filled') is not None else True
        return {'age': int(age_out), 'email': email, 'first_name': fn, 'last_name': ln, 'nickname': nn, 'profile_filled': pf, 'user_id': int(uid)}
    except PermissionError:
        raise
    except ValueError:
        raise
    except Exception as exc:
        msg = str(exc).lower() if exc else ''
        if 'valid' in msg:
            raise ValueError('validation_error')
        raise PermissionError('unauthorized')
