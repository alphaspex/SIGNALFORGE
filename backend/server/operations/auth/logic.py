import os
import hashlib
import hmac
import base64
import json
import time


def _b64url(data):
    return base64.urlsafe_b64encode(data).decode('utf-8').rstrip('=')


def _normalize_email(email):
    return email.strip().lower()


def _hash_password(password):
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"pbkdf2_sha256$100000${salt.hex()}${derived.hex()}"


def _verify_password(password, stored):
    try:
        if not isinstance(stored, str):
            return False
        parts = stored.split('$')
        if len(parts) != 4:
            return False
        algo, iterations_s, salt_hex, hash_hex = parts
        if algo != 'pbkdf2_sha256':
            return False
        iterations = int(iterations_s)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        derived = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
        return hmac.compare_digest(derived, expected)
    except Exception:
        return False


def _issue_token(user_id, email):
    secret = os.environ.get('JWT_SECRET') or os.environ.get('AUTH_SECRET') or 'dev-secret-change-me'
    now = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT'}
    payload = {'sub': str(user_id), 'user_id': user_id, 'email': email, 'iat': now, 'exp': now + 7 * 24 * 3600}
    header_b64 = _b64url(json.dumps(header, separators=(',', ':')).encode('utf-8'))
    payload_b64 = _b64url(json.dumps(payload, separators=(',', ':')).encode('utf-8'))
    signing_input = f"{header_b64}.{payload_b64}"
    signature = hmac.new(secret.encode('utf-8'), signing_input.encode('utf-8'), hashlib.sha256).digest()
    signature_b64 = _b64url(signature)
    return f"{signing_input}.{signature_b64}"


def _unwrap(result):
    if result is None:
        return None
    if isinstance(result, list):
        if not result:
            return None
        return _unwrap(result[0])
    if isinstance(result, dict):
        for key in ('result', 'data', 'user', 'row'):
            if key in result and isinstance(result[key], dict):
                return result[key]
            if key in result and isinstance(result[key], list):
                return _unwrap(result[key])
        return result
    return result


def _call_db(transport, action, payload):
    call_db = None
    if isinstance(transport, dict):
        call_db = transport.get('call_db')
    else:
        call_db = getattr(transport, 'call_db', None) if transport is not None else None
    if not callable(call_db):
        raise RuntimeError('call_db not available')
    result = call_db('db/users', action, payload)
    return _unwrap(result)


def _get_user_by_email(transport, email):
    try:
        return _call_db(transport, 'get_user_by_email', {'email': email})
    except Exception as e:
        msg = str(e).lower()
        if 'not found' in msg or '404' in msg:
            return None
        raise


def handle(*args, **kwargs):
    inputs = {}
    transport = None
    explicit_action = None
    # Parse variants: handle(inputs, transport), handle(action, inputs, transport), handle(inputs=..., transport=...)
    if 'inputs' in kwargs:
        inputs = kwargs.get('inputs') or {}
    if 'transport' in kwargs:
        transport = kwargs.get('transport')
    if 'action' in kwargs:
        explicit_action = kwargs.get('action')
    # Positional parsing
    if args:
        if len(args) == 1:
            # Could be inputs dict or transport? Prefer inputs if dict
            if isinstance(args[0], dict):
                if not inputs:
                    inputs = args[0]
            else:
                if transport is None:
                    transport = args[0]
        elif len(args) == 2:
            # (inputs, transport) or (action, inputs) - distinguish by first arg type
            if isinstance(args[0], str):
                explicit_action = args[0]
                if isinstance(args[1], dict):
                    inputs = args[1]
            else:
                inputs = args[0] if isinstance(args[0], dict) else {}
                transport = args[1]
        elif len(args) >= 3:
            # (action, inputs, transport)
            if isinstance(args[0], str):
                explicit_action = args[0]
            inputs = args[1] if isinstance(args[1], dict) else {}
            transport = args[2]
    if not isinstance(inputs, dict):
        inputs = {}
    # Strip client-supplied hash keys (never use them)
    inputs = {k: v for k, v in inputs.items() if k not in ('password_hash', 'passwordHash', 'hash')}
    action = explicit_action or inputs.get('action') or inputs.get('route_id')
    route_map = {'auth_register': 'register', 'auth_login': 'login'}
    if isinstance(action, str) and action in route_map:
        action = route_map[action]
    if action not in ('register', 'login'):
        return {'error': 'Unknown action', 'status': 400, 'status_code': 400}
    email_raw = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email_raw, str) or not isinstance(password, str) or not email_raw.strip() or not password.strip():
        return {'error': 'email and password are required', 'status': 400, 'status_code': 400}
    email = _normalize_email(email_raw)
    if '@' not in email or '.' not in email.split('@', 1)[1]:
        return {'error': 'Invalid email', 'status': 400, 'status_code': 400}
    try:
        if action == 'register':
            existing = _get_user_by_email(transport, email)
            if isinstance(existing, dict) and (existing.get('id') is not None or existing.get('user_id') is not None):
                return {'error': 'Email already registered', 'status': 409, 'status_code': 409}
            password_hash = _hash_password(password)
            created = _call_db(transport, 'create_user', {'email': email, 'password_hash': password_hash})
            if not isinstance(created, dict):
                raise RuntimeError('Failed to create user')
            user_id = int(created.get('id') or created.get('user_id'))
            email_out = created.get('email') or email
            profile_filled = bool(created.get('profile_filled', False))
            token = _issue_token(user_id, email_out)
            return {'token': token, 'user_id': user_id, 'email': email_out, 'profile_filled': profile_filled}
        else:
            row = _get_user_by_email(transport, email)
            if not isinstance(row, dict) or not row:
                return {'error': 'Invalid credentials', 'status': 401, 'status_code': 401}
            stored = row.get('password_hash')
            if not _verify_password(password, stored):
                return {'error': 'Invalid credentials', 'status': 401, 'status_code': 401}
            user_id = int(row.get('id') or row.get('user_id'))
            email_out = row.get('email') or email
            profile_filled = bool(row.get('profile_filled', False))
            token = _issue_token(user_id, email_out)
            return {'token': token, 'user_id': user_id, 'email': email_out, 'profile_filled': profile_filled}
    except Exception as e:
        return {'error': str(e) or 'Internal server error', 'status': 500, 'status_code': 500}
