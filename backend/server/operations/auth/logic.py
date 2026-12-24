import os
import hashlib
import hmac
import base64
import json
import time
import secrets

PORT = os.environ.get('PORT')

def _cors_origin():
    return os.environ.get('FRONTEND_ORIGIN') or os.environ.get('CORS_ORIGIN') or 'http://localhost:5173'

def handle_cors_preflight(inputs=None):
    origin = _cors_origin()
    return {'origin': origin, 'allowed_origin': origin, '_response': {'status': 200, 'headers': {'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Methods': 'GET,POST,OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type,Authorization'}}}

def _hash_password(password):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 200000)
    return 'pbkdf2_sha256$200000$' + salt.hex() + '$' + h.hex()

def _verify_password(password, stored):
    try:
        parts = str(stored).split('$')
        if len(parts) != 4 or parts[0] != 'pbkdf2_sha256':
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = parts[3]
        h = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, iterations)
        return hmac.compare_digest(h.hex(), expected)
    except Exception:
        return False

def _b64url_encode(data_bytes):
    return base64.urlsafe_b64encode(data_bytes).decode('utf-8').rstrip('=')

def _b64url_decode(s):
    s = str(s)
    padding = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + padding)

def _secret():
    s = (os.environ.get('TOKEN_SECRET') or '').strip()
    if s:
        return s
    generated = secrets.token_hex(32)
    os.environ['TOKEN_SECRET'] = generated
    return generated

def _make_token(user):
    payload = {'sub': int(user.get('id')), 'email': str(user.get('email')), 'role': str(user.get('role')), 'exp': int(time.time()) + 86400}
    payload_b64 = base64.urlsafe_b64encode(json.dumps(payload, separators=(',', ':'), sort_keys=True).encode()).decode().rstrip('=')
    signing_input = payload_b64
    sig_b64 = base64.urlsafe_b64encode(hmac.new(str(_secret()).encode(), signing_input.encode(), hashlib.sha256).digest()).decode().rstrip('=')
    token = payload_b64 + '.' + sig_b64
    return token

def _verify_token(token):
    try:
        if not token:
            return None
        token_str = str(token).strip()
        if token_str.lower().startswith('bearer '):
            token_str = token_str[7:].strip()
        if not token_str:
            return None
        parts = token_str.split('.')
        if len(parts) != 2:
            return None
        payload_b64 = parts[0].strip()
        sig_b64 = parts[1].strip()
        if not payload_b64 or not sig_b64:
            return None
        expected_digest = hmac.new(_secret().encode(), payload_b64.encode(), hashlib.sha256).digest()
        provided_digest = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_digest, provided_digest):
            return None
        pad = payload_b64 + '=' * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(pad.encode()))
        if not isinstance(payload, dict):
            return None
        sub = payload.get('sub')
        if type(sub) is not int or sub <= 0:
            return None
        email = payload.get('email')
        if not isinstance(email, str) or not email.strip():
            return None
        role = payload.get('role')
        if not isinstance(role, str) or not role.strip():
            return None
        exp = payload.get('exp')
        if type(exp) is not int:
            return None
        if exp <= int(time.time()):
            return None
        return payload
    except Exception:
        return None

def _ensure_admin_seed(transport):
    try:
        email = os.environ.get('ADMIN_EMAIL')
        password = os.environ.get('ADMIN_PASSWORD')
        name = os.environ.get('ADMIN_NAME')
        if email and password and name:
            call_db = transport.get('call_db') if isinstance(transport, dict) else None
            if call_db:
                pw_hash = _hash_password(password)
                call_db('users', 'upsert_admin', {'email': email, 'name': name, 'password_hash': pw_hash})
    except Exception:
        pass

def _error(status, message):
    return {'error': message, '_response': {'status': status}}

def _success(status, data):
    result = dict(data)
    result['_response'] = {'status': status}
    return result

def _get_body(inputs):
    body = inputs.get('body') if isinstance(inputs, dict) else None
    if isinstance(body, dict):
        return body
    return inputs if isinstance(inputs, dict) else {}

def _get_field(inputs, body, key):
    if key in body:
        return body.get(key)
    return inputs.get(key) if isinstance(inputs, dict) else None

def _ci_get(d, wanted):
    if not isinstance(d, dict):
        return None
    for k, v in d.items():
        if isinstance(k, str) and k.lower() == wanted and v:
            return v
    return None

def _get_token(inputs):
    if not isinstance(inputs, dict):
        return None
    headers = inputs.get('headers')
    auth = _ci_get(inputs, 'authorization') or _ci_get(headers, 'authorization')
    if auth:
        auth_str = str(auth).strip()
        if not auth_str:
            return None
        if auth_str.lower().startswith('bearer '):
            token_val = auth_str[7:].strip()
            return token_val or None
        return auth_str or None
    token = _ci_get(inputs, 'token') or _ci_get(headers, 'token')
    if token:
        token_str = str(token).strip()
        if not token_str:
            return None
        if token_str.lower().startswith('bearer '):
            token_str = token_str[7:].strip()
        return token_str or None
    return None

def _public_user(user):
    return {'id': user.get('id'), 'name': user.get('name'), 'email': user.get('email'), 'role': user.get('role')}

def handle(inputs, transport):
    _port = os.environ.get('PORT')
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    call_db = transport.get('call_db')
    if action in ('register', 'login', 'init'):
        _ensure_admin_seed(transport)
    if action == 'handle_cors_preflight':
        return handle_cors_preflight(inputs)
    if action == 'init':
        try:
            if call_db:
                call_db('users', 'init_table', {})
        except Exception:
            pass
        return {'_response': {'status': 200}}
    if action == 'register':
        body = _get_body(inputs)
        name = _get_field(inputs, body, 'name')
        email = _get_field(inputs, body, 'email')
        password = _get_field(inputs, body, 'password')
        if not isinstance(name, str) or not name.strip() or not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password:
            return _error(400, 'name, email and password are required')
        email = email.strip()
        name = name.strip()
        if '@' not in email or '.' not in email:
            return _error(400, 'invalid email')
        if len(password) < 6:
            return _error(400, 'password must be at least 6 characters')
        if not call_db:
            return _error(500, 'database unavailable')
        existing = call_db('users', 'get_user_by_email', {'email': email})
        if isinstance(existing, dict) and existing.get('found'):
            return _error(400, 'email already registered')
        pw_hash = _hash_password(password)
        created = call_db('users', 'create_user', {'email': email, 'name': name, 'password_hash': pw_hash, 'role': 'member'})
        if isinstance(created, dict) and created.get('error'):
            return _error(400, str(created.get('error')))
        user = created.get('user') if isinstance(created, dict) else None
        if isinstance(user, dict) and user.get('id') is not None:
            uid = user.get('id')
            uname = user.get('name') or name
            uemail = user.get('email') or email
            urole = user.get('role') or 'member'
        else:
            uid = created.get('id') if isinstance(created, dict) else None
            uname = name
            uemail = email
            urole = 'member'
        if uid is None:
            return _error(400, 'could not create user')
        token_user = {'id': uid, 'email': uemail, 'role': urole}
        token = _make_token(token_user)
        return _success(201, {'id': uid, 'name': uname, 'email': uemail, 'role': urole, 'token': token})
    if action == 'login':
        body = _get_body(inputs)
        email = _get_field(inputs, body, 'email')
        password = _get_field(inputs, body, 'password')
        if not isinstance(email, str) or not email.strip() or not isinstance(password, str) or not password:
            return _error(400, 'email and password are required')
        email = email.strip()
        if not call_db:
            return _error(500, 'database unavailable')
        result = call_db('users', 'get_user_by_email', {'email': email})
        if not isinstance(result, dict) or not result.get('found'):
            return _error(401, 'invalid credentials')
        user = result.get('user') or {}
        stored = user.get('password_hash') or ''
        if not _verify_password(password, stored):
            return _error(401, 'invalid credentials')
        token = _make_token(user)
        return _success(200, {'id': user.get('id'), 'name': user.get('name'), 'email': user.get('email'), 'role': user.get('role'), 'token': token})
    if action == 'get_me':
        token = _get_token(inputs)
        payload = _verify_token(token) if token else None
        if not payload:
            return _error(401, 'unauthorized')
        if not call_db:
            return _error(500, 'database unavailable')
        uid = payload.get('sub')
        result = call_db('users', 'get_user_by_id', {'id': uid})
        if not isinstance(result, dict) or not result.get('found'):
            return _error(401, 'unauthorized')
        user = result.get('user') or {}
        return _success(200, _public_user(user))
    if action == 'list_users':
        token = _get_token(inputs)
        payload = _verify_token(token) if token else None
        if not payload:
            return _error(401, 'unauthorized')
        if payload.get('role') != 'admin':
            return _error(403, 'forbidden')
        if not call_db:
            return _error(500, 'database unavailable')
        result = call_db('users', 'list_users', {})
        users = result.get('users') if isinstance(result, dict) else []
        safe = [_public_user(u) for u in (users or []) if isinstance(u, dict)]
        return _success(200, {'users': safe})
    return _error(400, 'unknown action')
