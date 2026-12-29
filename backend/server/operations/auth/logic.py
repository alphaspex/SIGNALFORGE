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
        raise LookupError('database unavailable')
    return fn('users', action, payload)


def _is_duplicate(text):
    s = str(text).lower()
    return any(x in s for x in ('duplicate', 'unique', 'already', '23505', 'exists'))


def _err(msg, status):
    return {'error': msg, 'status': status, 'status_code': status}


def _unwrap(rec):
    if isinstance(rec, dict) and rec.get('id') is None:
        for k in ('user', 'record', 'data', 'result'):
            v = rec.get(k)
            if isinstance(v, dict) and v.get('id') is not None:
                return v
    return rec


def _result(rec, email):
    rec = _unwrap(rec)
    uid = int(rec.get('id'))
    return {
        'id': uid,
        'email': str(rec.get('email') or email),
        'profile_completed': bool(rec.get('profile_completed') or False),
        'token': str(_token(uid)),
    }


def _fetch(transport, email):
    try:
        rec = _unwrap(_call_db(transport, 'get_user_by_email', {'email': email}))
    except Exception:
        return None
    if isinstance(rec, dict) and rec.get('id') is not None and not rec.get('error'):
        return rec
    return None


def handle(inputs, transport=None, *args, **kwargs):
    action = None
    payload = {}
    trans = {}
    for c in [inputs, transport] + list(args):
        if isinstance(c, str) and action is None:
            action = c
        elif isinstance(c, dict) and ('email' in c or 'password' in c or 'action' in c) and not payload:
            payload = c
        elif isinstance(c, dict) and 'call_db' in c:
            trans = c
        elif c is not None and hasattr(c, 'call_db'):
            trans = c
    if isinstance(kwargs.get('inputs'), dict):
        payload = kwargs['inputs']
    if kwargs.get('transport') is not None:
        trans = kwargs['transport']
    if isinstance(payload, dict) and payload.get('action'):
        action = payload['action']
    if not action:
        action = kwargs.get('action') or (trans.get('action') if isinstance(trans, dict) else None)
    transport = trans
    inputs = payload if isinstance(payload, dict) else {}
    action = str(action or '').lower()
    if action.endswith('register'):
        action = 'register'
    elif action.endswith('login'):
        action = 'login'
    if action not in ('register', 'login'):
        return _err('unknown action', 400)
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not email.strip() or '@' not in email.strip() or not isinstance(password, str) or not password:
        return _err('invalid credentials', 401 if action == 'login' else 400)
    email = email.strip().lower()
    if action == 'register':
        created = None
        try:
            created = _call_db(transport, 'create_user', {'email': email, 'password_hash': _hash_password(password)})
        except Exception as e:
            if _is_duplicate(e):
                return _err('email already registered', 409)
            created = _fetch(transport, email)
            if created is None:
                return _err('registration failed', 400)
        rec = _unwrap(created) if isinstance(created, dict) else None
        if not isinstance(rec, dict) or rec.get('id') is None or rec.get('error'):
            if isinstance(created, dict) and _is_duplicate(created.get('error', '')):
                return _err('email already registered', 409)
            fetched = _fetch(transport, email)
            if fetched is None:
                return _err('registration failed', 400)
            rec = fetched
        try:
            return _result(rec, email)
        except Exception:
            return _err('registration failed', 400)
    try:
        user = _call_db(transport, 'get_user_by_email', {'email': email})
    except Exception:
        return _err('invalid credentials', 401)
    rec = _unwrap(user) if isinstance(user, dict) else None
    if not isinstance(rec, dict) or not rec or rec.get('error') or rec.get('id') is None:
        return _err('invalid credentials', 401)
    if not rec.get('password_hash') or not _verify_password(password, rec.get('password_hash')):
        return _err('invalid credentials', 401)
    try:
        return _result(rec, email)
    except Exception:
        return _err('invalid credentials', 401)
