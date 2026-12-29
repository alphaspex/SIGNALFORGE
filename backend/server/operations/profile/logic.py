import os
import json
import base64
import hmac
import hashlib
import time


def _unauthorized():
    return {'error': 'unauthorized', 'status': 401, 'status_code': 401}


def _b64url_decode(segment):
    if not isinstance(segment, str):
        raise ValueError('invalid segment')
    s = segment.strip()
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode('ascii'))


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    for key in ('token', 'access_token', 'auth_token', '_token', 'authorization', 'Authorization'):
        val = inputs.get(key)
        if val is None:
            continue
        if not isinstance(val, str):
            val = str(val)
        val = val.strip()
        if not val:
            continue
        if key in ('authorization', 'Authorization'):
            if val[:7].lower() == 'bearer ':
                val = val[7:].strip()
        return val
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
    result = None
    if isinstance(transport, dict):
        fn = transport.get('call_db')
        if fn is None:
            return None
        result = fn('db/users', action_name, payload)
    else:
        fn = getattr(transport, 'call_db', None) if transport is not None else None
        if fn is None:
            return None
        result = fn('db/users', action_name, payload)
    # unwrap result/data wrappers
    seen = 0
    while isinstance(result, dict) and seen < 5:
        if 'result' in result and isinstance(result.get('result'), dict):
            result = result.get('result')
            seen += 1
            continue
        if 'data' in result and isinstance(result.get('data'), dict):
            # Only unwrap if data looks like user record or wrapper has no user fields
            if 'id' not in result and 'email' not in result:
                result = result.get('data')
                seen += 1
                continue
        break
    return result


def _determine_action(inputs, transport):
    action = None
    # transport action first per handoff, then inputs variants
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
    if action in ('profile_me', 'profile_save'):
        return action
    return action


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = _determine_action(inputs, transport)
    if action not in ('profile_me', 'profile_save'):
        return {'error': 'unknown_action', 'status': 400, 'status_code': 400}
    token = _extract_token(inputs)
    if not token:
        return _unauthorized()
    user_id = _verify_token(token)
    if user_id is None:
        return _unauthorized()
    if action == 'profile_me':
        try:
            result = _call_db(transport, 'get_user_by_id', {'id': user_id})
        except Exception:
            return _unauthorized()
        if not result or not isinstance(result, dict) or result.get('error') or result.get('id') is None:
            return _unauthorized()
        try:
            uid = int(result.get('id'))
        except Exception:
            return _unauthorized()
        return {
            'user_id': uid,
            'email': result.get('email') if isinstance(result.get('email'), str) else ('' if result.get('email') is None else str(result.get('email'))),
            'first_name': result.get('first_name'),
            'last_name': result.get('last_name'),
            'age': result.get('age'),
            'nickname': result.get('nickname'),
            'profile_filled': bool(result.get('profile_filled')) if 'profile_filled' in result and result.get('profile_filled') is not None else False,
        }
    # profile_save
    first_name = inputs.get('first_name')
    last_name = inputs.get('last_name')
    nickname = inputs.get('nickname')
    age = inputs.get('age')
    if not isinstance(first_name, str) or not first_name.strip():
        return {'error': 'validation_error', 'status': 400, 'status_code': 400}
    if not isinstance(last_name, str) or not last_name.strip():
        return {'error': 'validation_error', 'status': 400, 'status_code': 400}
    if not isinstance(nickname, str) or not nickname.strip():
        return {'error': 'validation_error', 'status': 400, 'status_code': 400}
    if age is None or isinstance(age, bool) or not isinstance(age, int):
        return {'error': 'validation_error', 'status': 400, 'status_code': 400}
    payload = {'id': user_id, 'first_name': first_name, 'last_name': last_name, 'age': age, 'nickname': nickname}
    try:
        result = _call_db(transport, 'update_profile', payload)
    except Exception:
        return _unauthorized()
    if not result or not isinstance(result, dict) or result.get('error') or result.get('id') is None:
        return _unauthorized()
    try:
        uid = int(result.get('id'))
    except Exception:
        return _unauthorized()
    email_val = result.get('email')
    return {
        'user_id': uid,
        'email': email_val if isinstance(email_val, str) else ('' if email_val is None else str(email_val)),
        'first_name': result.get('first_name') if result.get('first_name') is not None else first_name,
        'last_name': result.get('last_name') if result.get('last_name') is not None else last_name,
        'age': result.get('age') if result.get('age') is not None else age,
        'nickname': result.get('nickname') if result.get('nickname') is not None else nickname,
        'profile_filled': bool(result.get('profile_filled')) if 'profile_filled' in result and result.get('profile_filled') is not None else False,
    }
