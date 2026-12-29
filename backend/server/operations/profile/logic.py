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


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = _determine_action(inputs, transport)
    if action not in ('profile_me', 'profile_save'):
        raise ValueError('unknown_action')
    token = _extract_token(inputs, transport)
    if not token:
        raise AuthError('unauthorized')
    user_id = _verify_token(token)
    if user_id is None:
        raise AuthError('unauthorized')
    if action == 'profile_me':
        db = _call_db(transport, 'get_user_by_id', {'id': user_id})
        return {'user_id': int(db['id']), 'email': str(db['email']), 'first_name': db.get('first_name'), 'last_name': db.get('last_name'), 'nickname': db.get('nickname'), 'age': db.get('age'), 'profile_filled': bool(db['profile_filled']) if db.get('profile_filled') is not None else False}
    # profile_save - auth already done before validation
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
    db = _call_db(transport, 'update_profile', {'id': user_id, 'age': inputs['age'], 'first_name': inputs['first_name'], 'last_name': inputs['last_name'], 'nickname': inputs['nickname']})
    return {'user_id': int(db['id']), 'email': str(db['email']), 'first_name': str(db['first_name'] if db.get('first_name') is not None else inputs['first_name']), 'last_name': str(db['last_name'] if db.get('last_name') is not None else inputs['last_name']), 'nickname': str(db['nickname'] if db.get('nickname') is not None else inputs['nickname']), 'age': int(db['age'] if db.get('age') is not None else inputs['age']), 'profile_filled': bool(db['profile_filled']) if db.get('profile_filled') is not None else True}
