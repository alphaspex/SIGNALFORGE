import os
import json
import base64
import hmac
import hashlib
import time


class AuthError(Exception):
    pass


class Unauthorized(AuthError):
    pass


def _b64url_decode(segment):
    if not isinstance(segment, str):
        raise ValueError('invalid segment')
    s = segment.strip()
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode('ascii'))


def _clean_token(val, is_auth=False):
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


def _token_from_dict(d):
    if not isinstance(d, dict):
        return None
    for key in ('token', 'access_token', 'auth_token', '_token', 'authorization', 'Authorization'):
        if key in d:
            v = _clean_token(d.get(key), key in ('authorization', 'Authorization'))
            if v:
                return v
    # case-insensitive authorization
    for k, v in d.items():
        if isinstance(k, str) and k.lower() == 'authorization':
            t = _clean_token(v, True)
            if t:
                return t
    return None


def _header_token(headers):
    try:
        if headers is None:
            return None
        if isinstance(headers, dict):
            for k, v in headers.items():
                if isinstance(k, str) and k.lower() == 'authorization':
                    t = _clean_token(v, True)
                    if t:
                        return t
            return None
        if isinstance(headers, (list, tuple)):
            for item in headers:
                try:
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[0], str) and item[0].lower() == 'authorization':
                        t = _clean_token(item[1], True)
                        if t:
                            return t
                except Exception:
                    continue
            return None
        # object with items() or get()
        try:
            items = headers.items() if hasattr(headers, 'items') else None
        except Exception:
            items = None
        if items is not None:
            try:
                for k, v in items:
                    if isinstance(k, str) and k.lower() == 'authorization':
                        t = _clean_token(v, True)
                        if t:
                            return t
            except Exception:
                pass
            return None
        try:
            v = headers.get('authorization') or headers.get('Authorization')
        except Exception:
            v = None
        return _clean_token(v, True)
    except Exception:
        return None


def _token_from_headers(headers):
    return _header_token(headers)


def _cookie_token(cookies):
    try:
        if cookies is None:
            return None
        if isinstance(cookies, dict):
            for k in ('token', 'access_token', 'auth_token'):
                if k in cookies:
                    t = _clean_token(cookies.get(k))
                    if t:
                        return t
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
        # object with items/get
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


def _extract_token(inputs, transport=None):
    # headers/cookies from inputs and transport, dict/object/list forms
    containers = []
    if isinstance(inputs, dict):
        containers.append(inputs)
        for nk in ('body', 'query', 'params', 'data', 'request'):
            n = inputs.get(nk)
            if isinstance(n, dict):
                containers.append(n)
    if isinstance(transport, dict):
        containers.append(transport)
        req = transport.get('request')
        if isinstance(req, dict):
            containers.append(req)
    elif transport is not None:
        containers.append(transport)
        try:
            req = getattr(transport, 'request', None)
        except Exception:
            req = None
        if req is not None:
            containers.append(req)
    for c in containers:
        # headers / cookies
        if isinstance(c, dict):
            t = _header_token(c.get('headers')) or _cookie_token(c.get('cookies')) or _token_from_dict(c)
            if t:
                return t
            # nested headers inside request dict etc handled via containers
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
                v = _clean_token(raw, attr in ('authorization', 'Authorization'))
                if v:
                    return v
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


def _verify_token(token):
    if not token or not isinstance(token, str):
        return None
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = (header_b64 + '.' + payload_b64).encode('ascii')
        try:
            actual = _b64url_decode(sig_b64)
        except Exception:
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
        payload = json.loads(payload_bytes.decode('utf-8'))
        if not isinstance(payload, dict):
            return None
        if 'exp' in payload and payload.get('exp') is not None:
            exp = payload.get('exp')
            if isinstance(exp, bool):
                return None
            try:
                exp_val = float(exp)
            except Exception:
                return None
            if time.time() > exp_val:
                return None
        for key in ('user_id', 'id', 'sub', 'uid'):
            if key in payload and payload.get(key) is not None:
                return _coerce_user_id(payload.get(key))
        return None
    except Exception:
        return None


def _call_db(transport, action_name, payload):
    if isinstance(transport, dict):
        fn = transport.get('call_db')
    else:
        fn = getattr(transport, 'call_db', None) if transport is not None else None
    if fn is None:
        raise Unauthorized('unauthorized')
    result = fn('db/users', action_name, payload)
    if isinstance(result, tuple) and len(result) >= 2 and isinstance(result[1], dict):
        result = result[1]
    seen = 0
    while isinstance(result, dict) and seen < 10:
        if 'id' in result or 'email' in result:
            break
        unwrapped = False
        for wrap_key in ('result', 'data', 'user', 'record'):
            if wrap_key in result and isinstance(result.get(wrap_key), dict):
                result = result.get(wrap_key)
                unwrapped = True
                break
        if not unwrapped:
            break
        seen += 1
        if isinstance(result, tuple) and len(result) >= 2 and isinstance(result[1], dict):
            result = result[1]
    if not isinstance(result, dict) or result.get('error') or result.get('id') is None:
        raise Unauthorized('unauthorized')
    return result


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


def _uid_from_dict(d):
    try:
        if not isinstance(d, dict):
            return None
        for k in ('user_id', 'auth_user_id', 'id', 'sub', 'uid'):
            if k in d and d.get(k) is not None:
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
        if isinstance(container, dict):
            v = _uid_from_dict(container)
            if v is not None:
                return v
            for nk in ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session'):
                nested = container.get(nk)
                v = _uid_from_dict(nested) if isinstance(nested, dict) else _uid_from_obj(nested)
                if v is not None:
                    return v
            return None
        v = _uid_from_obj(container)
        if v is not None:
            return v
        for nk in ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session'):
            try:
                nested = getattr(container, nk, None)
            except Exception:
                nested = None
            v = _uid_from_dict(nested) if isinstance(nested, dict) else _uid_from_obj(nested)
            if v is not None:
                return v
        return None
    except Exception:
        return None


def _extract_user_id(inputs, transport):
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
    try:
        if isinstance(inputs, dict):
            for nk in ('auth', 'user', 'session', 'auth_user', 'identity', 'principal', 'current_user'):
                nested = inputs.get(nk)
                v = _uid_from_dict(nested) if isinstance(nested, dict) else _uid_from_obj(nested)
                if v is not None:
                    return v
            for k in ('user_id', 'auth_user_id', 'uid'):
                if k in inputs and inputs.get(k) is not None:
                    v = _coerce_user_id(inputs.get(k))
                    if v is not None:
                        return v
    except Exception:
        pass
    try:
        token = _extract_token(inputs, transport)
        if token:
            v = _verify_token(token)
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
        if not isinstance(c, str):
            try:
                c = str(c)
            except Exception:
                continue
        s = c.strip()
        if s in ('profile_me', 'profile_save'):
            return s
        if '/api/profile/save' in s or s.endswith('/save'):
            return 'profile_save'
        if '/api/profile/me' in s or s.endswith('/me'):
            return 'profile_me'
        if s:
            return s
    return 'profile_me'


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = _determine_action_safe(inputs, transport)
    if action not in ('profile_me', 'profile_save'):
        raise ValueError('validation_error')
    user_id = _extract_user_id(inputs, transport)
    if user_id is None:
        raise Unauthorized('unauthorized')
    if action == 'profile_me':
        db = _call_db(transport, 'get_user_by_id', {'id': user_id})
        if not isinstance(db, dict) or db.get('id') is None or db.get('email') is None:
            raise Unauthorized('unauthorized')
        uid = _coerce_user_id(db.get('id'))
        if uid is None:
            raise Unauthorized('unauthorized')
        email = str(db['email'])
        age_val = db.get('age')
        if age_val is not None:
            if isinstance(age_val, bool):
                age_val = None
            else:
                try:
                    age_val = int(age_val)
                except Exception:
                    age_val = None
        return {'user_id': uid, 'email': email, 'first_name': db.get('first_name'), 'last_name': db.get('last_name'), 'nickname': db.get('nickname'), 'age': age_val, 'profile_filled': bool(db['profile_filled']) if db.get('profile_filled') is not None else False}
    age = inputs.get('age')
    first_name = inputs.get('first_name')
    last_name = inputs.get('last_name')
    nickname = inputs.get('nickname')
    if isinstance(age, bool) or not isinstance(age, int):
        raise ValueError('validation_error')
    if not isinstance(first_name, str) or not first_name.strip():
        raise ValueError('validation_error')
    if not isinstance(last_name, str) or not last_name.strip():
        raise ValueError('validation_error')
    if not isinstance(nickname, str) or not nickname.strip():
        raise ValueError('validation_error')
    db = _call_db(transport, 'update_profile', {'id': user_id, 'age': age, 'first_name': first_name, 'last_name': last_name, 'nickname': nickname})
    if not isinstance(db, dict) or db.get('id') is None or db.get('email') is None:
        raise Unauthorized('unauthorized')
    uid = _coerce_user_id(db.get('id'))
    if uid is None:
        uid = user_id
    email = str(db['email'])
    if not email:
        raise Unauthorized('unauthorized')
    fn = str(db['first_name']) if db.get('first_name') is not None else str(first_name)
    ln = str(db['last_name']) if db.get('last_name') is not None else str(last_name)
    nn = str(db['nickname']) if db.get('nickname') is not None else str(nickname)
    try:
        age_out = int(db['age']) if db.get('age') is not None and not isinstance(db.get('age'), bool) else int(age)
    except Exception:
        age_out = int(age)
    pf = bool(db['profile_filled']) if db.get('profile_filled') is not None else True
    return {'user_id': uid, 'email': email, 'first_name': fn, 'last_name': ln, 'nickname': nn, 'age': age_out, 'profile_filled': pf}
