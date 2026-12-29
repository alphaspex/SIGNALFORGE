import base64
import hashlib
import hmac
import os
import secrets


def _hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    return f"pbkdf2_sha256$100000${salt.hex()}${dk.hex()}"


def _verify_password(password, stored):
    try:
        algo, iterations, salt_hex, hash_hex = str(stored).split('$')
        if algo != 'pbkdf2_sha256':
            return False
        dk = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


def _token(user_id):
    key = os.environ.get('DATABASE_URL', 'titankron-auth').encode()
    payload = base64.urlsafe_b64encode(str(user_id).encode()).decode().rstrip('=')
    sig = hmac.new(key, str(user_id).encode(), hashlib.sha256).hexdigest()[:32]
    return f"{payload}.{sig}"


def _call_db(transport, action, payload):
    fn = transport.get('call_db') if isinstance(transport, dict) else getattr(transport, 'call_db', None)
    if fn is None:
        return {'error': 'database unavailable'}
    return fn('users', action, payload)


def _result(user, email):
    return {
        'email': user.get('email') or email,
        'id': int(user['id']),
        'profile_completed': bool(user.get('profile_completed', False)),
        'token': _token(user['id']),
    }


def handle(inputs, transport=None, *args, **kwargs):
    # Support handle(action, inputs, transport) as well as handle(inputs, transport)
    if isinstance(inputs, str):
        action = inputs
        inputs = args[0] if args else kwargs.get('inputs', {})
        if transport is None and len(args) > 1:
            transport = args[1]
    else:
        inputs = inputs or {}
        action = inputs.get('action') or kwargs.get('action')
        if not action and isinstance(transport, dict):
            action = transport.get('action')
    if transport is None:
        transport = kwargs.get('transport', {})
    action = str(action or '').lower()
    if action.endswith('register'):
        action = 'register'
    elif action.endswith('login'):
        action = 'login'
    if action not in ('register', 'login'):
        return {'error': 'unknown action'}
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not email.strip() or '@' not in email.strip() or not isinstance(password, str) or not password:
        return {'error': 'invalid credentials'}
    email = email.strip().lower()
    if action == 'register':
        existing = _call_db(transport, 'get_user_by_email', {'email': email})
        if isinstance(existing, dict) and existing.get('id') is not None:
            return {'error': 'email already registered'}
        created = _call_db(transport, 'create_user', {
            'email': email,
            'password_hash': _hash_password(password),
            'first_name': None,
            'last_name': None,
            'age': None,
            'nickname': None,
        })
        if not isinstance(created, dict) or created.get('id') is None:
            return {'error': 'registration failed'}
        return _result(created, email)
    user = _call_db(transport, 'get_user_by_email', {'email': email})
    if not isinstance(user, dict) or user.get('id') is None or not user.get('password_hash') or not _verify_password(password, user.get('password_hash')):
        return {'error': 'invalid credentials'}
    return _result(user, email)
