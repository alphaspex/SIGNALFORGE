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
    if is_auth and val[:7].lower() == 'bearer ':
        val = val[7:].strip()
    elif val[:7].lower() == 'bearer ':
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
    return None


def _token_from_headers(headers):
    if not isinstance(headers, dict):
        return None
    for key in ('Authorization', 'authorization'):
        if key in headers:
            v = _clean_token(headers.get(key), True)
            if v:
                return v
    return None


def _extract_token(inputs, transport=None):
    # inputs direct
    if isinstance(inputs, dict):
        v = _token_from_dict(inputs)
        if v:
            return v
        for nest_key in ('body', 'query', 'params', 'data'):
            nested = inputs.get(nest_key)
            if isinstance(nested, dict):
                v = _token_from_dict(nested)
                if v:
                    return v
                v = _token_from_headers(nested.get('headers'))
                if v:
                    return v
    # transport dict
    if isinstance(transport, dict):
        v = _token_from_dict(transport)
        if v:
            return v
        v = _token_from_headers(transport.get('headers'))
        if v:
            return v
        req = transport.get('request')
        if isinstance(req, dict):
            v = _token_from_dict(req)
            if v:
                return v
            v = _token_from_headers(req.get('headers'))
            if v:
                return v
        elif req is not None:
            for attr in ('token', 'access_token', 'auth_token', 'authorization', 'Authorization'):
                try:
                    raw = getattr(req, attr, None)
                except Exception:
                    raw = None
                v = _clean_token(raw, attr in ('authorization', 'Authorization'))
                if v:
                    return v
            try:
                hdrs = getattr(req, 'headers', None)
            except Exception:
                hdrs = None
            v = _token_from_headers(hdrs)
            if v:
                return v
    elif transport is not None:
        for attr in ('token', 'access_token', 'auth_token', 'authorization', 'Authorization'):
            try:
                raw = getattr(transport, attr, None)
            except Exception:
                raw = None
            v = _clean_token(raw, attr in ('authorization', 'Authorization'))
            if v:
                return v
        try:
            hdrs = getattr(transport, 'headers', None)
        except Exception:
            hdrs = None
        v = _token_from_headers(hdrs)
        if v:
            return v
        try:
            req = getattr(transport, 'request', None)
        except Exception:
            req = None
        if isinstance(req, dict):
            v = _token_from_dict(req)
            if v:
                return v
            v = _token_from_headers(req.get('headers'))
            if v:
                return v
        elif req is not None:
            for attr in ('token', 'access_token', 'auth_token', 'authorization', 'Authorization'):
                try:
                    raw = getattr(req, attr, None)
                except Exception:
                    raw = None
                v = _clean_token(raw, attr in ('authorization', 'Authorization'))
                if v:
                    return v
            try:
                hdrs2 = getattr(req, 'headers', None)
            except Exception:
                hdrs2 = None
            v = _token_from_headers(hdrs2)
            if v:
                return v
    return None


def _verify_token(token):
    secret = os.environ.get('JWT_SECRET') or os.environ.get('AUTH_SECRET') or ''
    if not secret or not token:
        return None
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        signing_input = (header_b64 + '.' + payload_b64).encode('ascii')
        expected = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
        actual = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected, actual):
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
        user_id = None
        found = False
        for key in ('user_id', 'id', 'sub'):
            if key in payload and payload.get(key) is not None:
                raw = payload.get(key)
                found = True
                if isinstance(raw, bool):
                    return None
                if isinstance(raw, int):
                    user_id = raw
                elif isinstance(raw, float):
                    if not raw.is_integer():
                        return None
                    user_id = int(raw)
                elif isinstance(raw, str):
                    raw_s = raw.strip()
                    if not raw_s:
                        return None
                    try:
                        user_id = int(raw_s)
                    except Exception:
                        try:
                            f = float(raw_s)
                        except Exception:
                            return None
                        if not f.is_integer():
                            return None
                        user_id = int(f)
                else:
                    return None
                break
        if not found or user_id is None:
            return None
        return user_id
    except Exception:
        return None


def _call_db(transport, action_name, payload):
    if isinstance(transport, dict):
        fn = transport.get('call_db')
    else:
        fn = getattr(transport, 'call_db', None) if transport is not None else None
    if fn is None:
        raise RuntimeError('db transport unavailable')
    result = fn('db/users', action_name, payload)
    if isinstance(result, tuple) and len(result) >= 2 and isinstance(result[1], dict):
        result = result[1]
    seen = 0
    while isinstance(result, dict) and seen < 10:
        unwrapped = False
        if 'id' not in result and 'email' not in result:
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
    if not isinstance(result, dict) or result is None or result.get('error') or result.get('id') is None:
        raise RuntimeError(str(result))
    return result


def _determine_action(inputs, transport):
    action = None
    try:
        if isinstance(transport, dict):
            action = transport.get('action')
        elif transport is not None:
            action = getattr(transport, 'action', None)
    except Exception:
        action = None
    if not action and isinstance(inputs, dict):
        action = inputs.get('action') or inputs.get('_action') or inputs.get('route_id')
    if not action:
        return 'profile_me'
    if not isinstance(action, str):
        action = str(action)
    action = action.strip()
    return action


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
        for k in ('user_id', 'id', 'sub', 'uid'):
            if k in d and d.get(k) is not None:
                v = _coerce_user_id(d.get(k))
                if v is not None:
                    return v
        return None
    except Exception:
        return None


def _header_token(headers):
    try:
        if not isinstance(headers, dict):
            return None
        for k, v in headers.items():
            try:
                if isinstance(k, str) and k.lower() == 'authorization':
                    t = _clean_token(v, True)
                    if t:
                        return t
            except Exception:
                continue
        return None
    except Exception:
        return None


def _cookie_token(cookies):
    try:
        if isinstance(cookies, dict):
            for k in ('token', 'access_token', 'auth_token'):
                if k in cookies:
                    t = _clean_token(cookies.get(k))
                    if t:
                        return t
            return None
        if isinstance(cookies, str):
            for part in cookies.split(';'):
                if '=' in part:
                    kk, vv = part.split('=', 1)
                    if kk.strip() in ('token', 'access_token', 'auth_token'):
                        t = _clean_token(vv.strip())
                        if t:
                            return t
        return None
    except Exception:
        return None


def _extract_user_id(inputs, transport):
    try:
        # (1) trusted transport identity
        try:
            if isinstance(transport, dict):
                v = _uid_from_dict(transport)
                if v is not None:
                    return v
                for nk in ('user', 'auth', 'auth_user', 'session', 'identity'):
                    nested = transport.get(nk)
                    v = _uid_from_dict(nested)
                    if v is not None:
                        return v
                    if nested is not None and not isinstance(nested, dict):
                        for attr in ('user_id', 'id', 'sub', 'uid'):
                            try:
                                v = _coerce_user_id(getattr(nested, attr, None))
                            except Exception:
                                v = None
                            if v is not None:
                                return v
            elif transport is not None:
                for attr in ('user_id', 'id', 'sub', 'uid'):
                    try:
                        v = _coerce_user_id(getattr(transport, attr, None))
                    except Exception:
                        v = None
                    if v is not None:
                        return v
                for nk in ('user', 'auth', 'auth_user', 'session', 'identity'):
                    try:
                        nested = getattr(transport, nk, None)
                    except Exception:
                        nested = None
                    v = _uid_from_dict(nested)
                    if v is not None:
                        return v
        except Exception:
            pass
        # (2) inputs nested framework-injected auth/user/session
        try:
            if isinstance(inputs, dict):
                for nk in ('auth', 'user', 'session', 'auth_user', 'identity'):
                    v = _uid_from_dict(inputs.get(nk))
                    if v is not None:
                        return v
        except Exception:
            pass
        # (3) JWT from headers/tokens/cookies/nested
        try:
            token = None
            # transport headers first (case-insensitive)
            try:
                if isinstance(transport, dict):
                    token = _header_token(transport.get('headers'))
                    if not token:
                        token = _cookie_token(transport.get('cookies'))
                    if not token:
                        req = transport.get('request')
                        if isinstance(req, dict):
                            token = _header_token(req.get('headers')) or _cookie_token(req.get('cookies')) or _token_from_dict(req)
                        elif req is not None:
                            try:
                                token = _header_token(getattr(req, 'headers', None)) or _cookie_token(getattr(req, 'cookies', None))
                            except Exception:
                                token = None
                elif transport is not None:
                    try:
                        token = _header_token(getattr(transport, 'headers', None)) or _cookie_token(getattr(transport, 'cookies', None))
                    except Exception:
                        token = None
            except Exception:
                token = None
            if not token and isinstance(inputs, dict):
                token = _header_token(inputs.get('headers')) or _cookie_token(inputs.get('cookies'))
                if not token:
                    # nested containers may hold headers/cookies/tokens
                    for nk in ('body', 'query', 'params', 'data', 'request'):
                        nested = inputs.get(nk)
                        if isinstance(nested, dict):
                            token = _header_token(nested.get('headers')) or _cookie_token(nested.get('cookies')) or _token_from_dict(nested)
                            if token:
                                break
            if not token:
                try:
                    token = _extract_token(inputs, transport)
                except Exception:
                    token = None
            if token:
                v = _verify_token(token)
                if v is not None:
                    return v
        except Exception:
            pass
        return None
    except Exception:
        return None


def _determine_action_safe(inputs, transport):
    try:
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
                for k in ('action', 'route_id', 'path'):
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
    except Exception:
        return 'profile_me'


def _err(status, error):
    return {'ok': False, 'status': status, 'status_code': status, 'error': error}


def handle(inputs, transport):
    try:
        if not isinstance(inputs, dict):
            inputs = {}
        action = _determine_action_safe(inputs, transport)
        if action not in ('profile_me', 'profile_save'):
            return _err(400, 'validation_error')
        user_id = _extract_user_id(inputs, transport)
        if user_id is None:
            return _err(401, 'unauthorized')
        if action == 'profile_me':
            try:
                db = _call_db(transport, 'get_user_by_id', {'id': user_id})
            except Exception:
                return _err(404, 'not_found')
            if not isinstance(db, dict) or db.get('id') is None or db.get('email') is None:
                return _err(404, 'not_found')
            try:
                uid = int(db['id'])
                email = str(db['email'])
            except Exception:
                return _err(404, 'not_found')
            age_val = db.get('age')
            if age_val is not None:
                try:
                    age_val = int(age_val) if not isinstance(age_val, bool) else None
                except Exception:
                    age_val = None
            return {'user_id': uid, 'email': email, 'first_name': db.get('first_name'), 'last_name': db.get('last_name'), 'nickname': db.get('nickname'), 'age': age_val, 'profile_filled': bool(db['profile_filled']) if db.get('profile_filled') is not None else False}
        # profile_save
        age = inputs.get('age')
        first_name = inputs.get('first_name')
        last_name = inputs.get('last_name')
        nickname = inputs.get('nickname')
        if isinstance(age, bool) or not isinstance(age, int):
            return _err(400, 'validation_error')
        if not isinstance(first_name, str) or not first_name.strip():
            return _err(400, 'validation_error')
        if not isinstance(last_name, str) or not last_name.strip():
            return _err(400, 'validation_error')
        if not isinstance(nickname, str) or not nickname.strip():
            return _err(400, 'validation_error')
        try:
            db = _call_db(transport, 'update_profile', {'id': user_id, 'age': age, 'first_name': first_name, 'last_name': last_name, 'nickname': nickname})
        except Exception:
            return _err(404, 'not_found')
        if not isinstance(db, dict) or db.get('id') is None:
            return _err(404, 'not_found')
        try:
            uid = int(db['id'])
            email = str(db['email']) if db.get('email') is not None else ''
            fn = str(db['first_name']) if db.get('first_name') is not None else str(first_name)
            ln = str(db['last_name']) if db.get('last_name') is not None else str(last_name)
            nn = str(db['nickname']) if db.get('nickname') is not None else str(nickname)
            age_out = int(db['age']) if db.get('age') is not None else int(age)
            pf = bool(db['profile_filled']) if db.get('profile_filled') is not None else True
        except Exception:
            return _err(500, 'internal_error')
        if not email:
            return _err(404, 'not_found')
        return {'user_id': uid, 'email': email, 'first_name': fn, 'last_name': ln, 'nickname': nn, 'age': age_out, 'profile_filled': pf}
    except Exception:
        return _err(500, 'internal_error')
