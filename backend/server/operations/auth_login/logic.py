import os
import re
import hmac
import hashlib
import base64
import json


def handle(inputs, transport):
    action = transport.get('action') or inputs.get('action')
    if action != 'auth_login':
        return {'success': False, 'error': 'Invalid action'}

    email = inputs.get('email')
    password = inputs.get('password')

    if not isinstance(email, str) or not email.strip():
        return {'success': False, 'error': 'Invalid credentials'}

    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email.strip()):
        return {'success': False, 'error': 'Invalid credentials'}

    if not isinstance(password, str) or len(password) < 8:
        return {'success': False, 'error': 'Invalid credentials'}

    email = email.strip()

    user = transport['call_db']('db/users', 'get_user_by_email', {'email': email})
    if not user:
        return {'success': False, 'error': 'Invalid credentials'}

    import bcrypt

    stored_hash = user.get('password_hash')
    if not stored_hash:
        return {'success': False, 'error': 'Invalid credentials'}

    try:
        password_bytes = password.encode('utf-8')
        hash_bytes = stored_hash.encode('utf-8') if isinstance(stored_hash, str) else stored_hash
        if not bcrypt.checkpw(password_bytes, hash_bytes):
            return {'success': False, 'error': 'Invalid credentials'}
    except Exception:
        return {'success': False, 'error': 'Invalid credentials'}

    session_secret = os.environ.get('SESSION_SECRET')
    if not session_secret:
        return {'success': False, 'error': 'Invalid credentials'}

    payload = {
        'sub': str(user.get('id')),
        'email': email,
        'profile_filled': bool(user.get('profile_filled', False)),
    }
    header = base64.urlsafe_b64encode(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode()).rstrip(b'=').decode()
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload, separators=(',', ':')).encode()).rstrip(b'=').decode()
    signing_input = (header + '.' + payload_b64).encode()
    signature = base64.urlsafe_b64encode(
        hmac.new(session_secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
    ).rstrip(b'=').decode()
    session_token = header + '.' + payload_b64 + '.' + signature

    return {
        'success': True,
        'user': {
            'id': str(user.get('id')),
            'email': email,
            'profile_filled': bool(user.get('profile_filled', False)),
        },
        'session_token': session_token,
    }
