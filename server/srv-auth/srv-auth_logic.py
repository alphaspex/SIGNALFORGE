import hashlib
import secrets
import re

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'action': 'string', 'email': 'string', 'password': 'string', 'name': 'string?'})
    ctx.outputs({'ok': 'boolean', 'token': 'string?', 'user': 'dict?', 'error': 'string?'})
    ctx.uses('hashlib')
    ctx.uses('secrets')
    ctx.uses('re')
# <<< declare_contract

# >>> handle
def handle(inputs):
    g = globals()
    if '_auth_users' not in g:
        g['_auth_users'] = {}
        g['_auth_sessions'] = {}
        _salt = secrets.token_bytes(16)
        _hash = hashlib.pbkdf2_hmac('sha256', 'demo1234'.encode('utf-8'), _salt, 60000)
        g['_auth_users']['demo@flowboard.app'] = {'email': 'demo@flowboard.app', 'name': 'Demo User', 'salt': _salt.hex(), 'hash': _hash.hex()}
    users = g['_auth_users']
    sessions = g['_auth_sessions']
    action = str(inputs.get('action') or '').strip().lower()
    email = str(inputs.get('email') or '').strip().lower()
    password = str(inputs.get('password') or '')
    name = str(inputs.get('name') or '').strip()
    if action not in ('signup', 'login'):
        return {'ok': False, 'error': 'Invalid action'}
    if not email or not password:
        return {'ok': False, 'error': 'Invalid email or password' if action == 'login' else 'Email and password are required'}
    if action == 'signup':
        if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
            return {'ok': False, 'error': 'Invalid email format'}
        if len(password) < 6:
            return {'ok': False, 'error': 'Password must be at least 6 characters'}
        if email in users:
            return {'ok': False, 'error': 'Email already registered'}
        if not name:
            name = email.split('@')[0]
        salt = secrets.token_bytes(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 60000)
        users[email] = {'email': email, 'name': name, 'salt': salt.hex(), 'hash': hashed.hex()}
        token = secrets.token_urlsafe(32)
        sessions[token] = email
        return {'ok': True, 'token': token, 'user': {'email': email, 'name': name}}
    user = users.get(email)
    if not user:
        return {'ok': False, 'error': 'Invalid email or password'}
    salt = bytes.fromhex(user['salt'])
    hashed = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 60000)
    if not secrets.compare_digest(hashed.hex(), user['hash']):
        return {'ok': False, 'error': 'Invalid email or password'}
    token = secrets.token_urlsafe(32)
    sessions[token] = email
    return {'ok': True, 'token': token, 'user': {'email': user['email'], 'name': user['name']}}
# <<< handle
