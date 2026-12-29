import base64
import hashlib
import hmac
import os
import secrets

RULES = [{'route_id': 'auth_login', 'action': 'login', 'error_status': 401, 'bypass_success_validation': True, 'error_body': {'ok': False, 'error': 'invalid credentials', 'status': 401}}]


class ApiError(Exception):
    def __init__(self, message, status=401, *args, **kwargs):
        for k in ('status_code', 'http_status'):
            if k in kwargs:
                status = kwargs.pop(k)
        if isinstance(kwargs.get('code'), int):
            status = kwargs.pop('code')
        super().__init__(message)
        self.message = message
        self.error = message
        self.ok = False
        self.status = status
        self.status_code = status
        self.http_status = status
        self.code = status


HttpError = ApiError


def _hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    return f"pbkdf2_sha256$100000${salt.hex()}${dk.hex()}"


def _verify_password(password, stored):
    try:
        if not password or not stored:
            return False
        algo, iterations, salt_hex, hash_hex = str(stored).split('$')
        if algo != 'pbkdf2_sha256':
            return False
        dk = hashlib.pbkdf2_hmac('sha256', str(password).encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


def _token(user_id):
    key = os.environ.get('DATABASE_URL', 'titankron-auth').encode()
    payload = base64.urlsafe_b64encode(str(user_id).encode()).decode().rstrip('=')
    sig = hmac.new(key, str(user_id).encode(), hashlib.sha256).hexdigest()[:32]
    return f"{payload}.{sig}"


def _invalid():
    raise ApiError('invalid credentials', status=401)


def _call_db(transport, action, payload):
    fn = transport.get('call_db') if isinstance(transport, dict) else getattr(transport, 'call_db', None)
    if fn is None:
        raise LookupError('database unavailable')
    return fn('users', action, payload)


def _is_duplicate(text):
    s = str(text).lower()
    return any(x in s for x in ('duplicate', 'unique', 'already', '23505', 'exists'))


def _unwrap(rec):
    if isinstance(rec, dict) and rec.get('id') is None:
        for k in ('user', 'record', 'data', 'result'):
            v = rec.get(k)
            if isinstance(v, dict) and v.get('id') is not None:
                return v
    return rec


def _bad(rec):
    return not isinstance(rec, dict) or not rec or rec.get('id') is None or bool(rec.get('error')) or rec.get('ok') is False


def _result(rec, email):
    try:
        uid = int(rec.get('id'))
        out_email = str(rec.get('email') or email)
        token = str(_token(uid))
    except Exception:
        raise ApiError('invalid user record', status=500)
    if not token or not out_email:
        raise ApiError('invalid user record', status=500)
    return {'email': out_email, 'id': uid, 'profile_completed': bool(rec.get('profile_completed') or False), 'token': token}


def _get_user(transport, email):
    try:
        rec = _unwrap(_call_db(transport, 'get_user_by_email', {'email': email}))
    except Exception:
        return None
    return None if _bad(rec) else rec


def handle(inputs, transport):
    action = None
    if isinstance(inputs, str):
        action = inputs
        inputs = {}
    if isinstance(transport, str):
        action = action or transport
        transport = {}
    if isinstance(inputs, dict) and 'call_db' in inputs and not (isinstance(transport, dict) and 'call_db' in transport):
        inputs, transport = (transport if isinstance(transport, dict) else {}), inputs
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {'call_db': getattr(transport, 'call_db', None), 'action': getattr(transport, 'action', None)}
    for src in (inputs, transport):
        if isinstance(src, dict):
            for k in ('action', 'route_id', 'path'):
                if not action and src.get(k):
                    action = str(src[k])
    action = str(action or '').lower()
    if action.endswith('register'):
        action = 'register'
    elif action.endswith('login'):
        action = 'login'
    if action not in ('register', 'login'):
        raise ApiError('unknown action', status=400)
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not email.strip() or '@' not in email.strip() or not isinstance(password, str) or not password:
        if action == 'login':
            _invalid()
        raise ApiError('invalid credentials', status=400)
    email = email.strip().lower()
    if action == 'register':
        if _get_user(transport, email) is not None:
            raise ApiError('email already registered', status=409)
        try:
            created = _unwrap(_call_db(transport, 'create_user', {'email': email, 'password_hash': _hash_password(password)}))
        except ApiError:
            raise
        except Exception as e:
            if _is_duplicate(e):
                raise ApiError('email already registered', status=409)
            raise ApiError('database error', status=500)
        if _bad(created):
            err = str(created.get('error') or created.get('message') or '') if isinstance(created, dict) else ''
            if _is_duplicate(err):
                raise ApiError('email already registered', status=409)
            raise ApiError('database error', status=500)
        return _result(created, email)
    try:
        user = _unwrap(_call_db(transport, 'get_user_by_email', {'email': email}))
    except Exception:
        _invalid()
    if _bad(user) or not user.get('password_hash'):
        _invalid()
    try:
        int(user.get('id'))
    except Exception:
        _invalid()
    if not _verify_password(password, user.get('password_hash')):
        _invalid()
    return _result(user, email)
