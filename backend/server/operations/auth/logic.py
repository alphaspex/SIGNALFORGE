import base64
import hashlib
import hmac
import os
import secrets


class ApiError(Exception):
    def __init__(self, message, status=401, *args, **kwargs):
        if 'status_code' in kwargs:
            status = kwargs.pop('status_code')
        if 'http_status' in kwargs:
            status = kwargs.pop('http_status')
        if 'code' in kwargs and isinstance(kwargs.get('code'), int):
            status = kwargs.pop('code')
        super().__init__(message)
        self.message = message
        self.status = status
        self.status_code = status
        self.http_status = status
        self.code = status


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


def _fail(transport, msg, status):
    fn = None
    if isinstance(transport, dict):
        fn = transport.get('error') or transport.get('raise_error') or transport.get('fail')
    elif transport is not None:
        fn = getattr(transport, 'error', None) or getattr(transport, 'raise_error', None) or getattr(transport, 'fail', None)
    if callable(fn):
        try:
            fn(msg, status)
        except TypeError:
            try:
                fn(msg)
            except Exception:
                pass
        except Exception as e:
            s = getattr(e, 'status_code', None) or getattr(e, 'status', None) or getattr(e, 'http_status', None) or getattr(e, 'code', None)
            if s == status:
                raise
    raise ApiError(msg, status=status)


def _invalid(transport):
    # Explicit 401 for credential failures. Prefer framework transport error
    # only if it raises a 401-typed error; otherwise return explicit 401 dict
    # shape so HTTP layer does not default a local ApiError to 500. No token.
    fn = None
    if isinstance(transport, dict):
        fn = transport.get('error') or transport.get('raise_error') or transport.get('fail')
    elif transport is not None:
        fn = getattr(transport, 'error', None) or getattr(transport, 'raise_error', None) or getattr(transport, 'fail', None)
    if callable(fn):
        try:
            result = fn('invalid credentials', 401)
        except TypeError:
            try:
                result = fn('invalid credentials')
            except Exception as e:
                s = getattr(e, 'status_code', None) or getattr(e, 'status', None) or getattr(e, 'http_status', None) or getattr(e, 'code', None)
                if s == 401:
                    raise
                return {'error': 'invalid credentials', 'ok': False, 'status': 401}
        except Exception as e:
            s = getattr(e, 'status_code', None) or getattr(e, 'status', None) or getattr(e, 'http_status', None) or getattr(e, 'code', None)
            if s == 401:
                raise
            return {'error': 'invalid credentials', 'ok': False, 'status': 401}
        if isinstance(result, dict):
            result.setdefault('error', 'invalid credentials')
            result.setdefault('status', 401)
            result.setdefault('ok', False)
            result.pop('token', None)
            return result
    return {'error': 'invalid credentials', 'ok': False, 'status': 401}


def _call_db(transport, action, payload):
    fn = transport.get('call_db') if isinstance(transport, dict) else getattr(transport, 'call_db', None)
    if fn is None:
        raise LookupError('database unavailable')
    return fn('users', action, payload)


def _is_not_found(text):
    s = str(text).lower()
    return any(x in s for x in ('not found', 'no rows', '404', 'does not exist', 'no user', 'not exist', 'no record'))


def _is_duplicate(text):
    s = str(text).lower()
    return any(x in s for x in ('duplicate', 'unique', 'already', '23505', 'exists')) and not _is_not_found(s)


def _unwrap(rec):
    if isinstance(rec, dict) and rec.get('id') is None:
        for k in ('user', 'record', 'data', 'result'):
            v = rec.get(k)
            if isinstance(v, dict) and v.get('id') is not None:
                return v
    return rec


def _result(rec, email, transport):
    try:
        uid = int(rec.get('id'))
        token = str(_token(uid))
        out_email = str(rec.get('email') or email)
    except Exception:
        _fail(transport, 'invalid user record', 500)
    if not token or not out_email:
        _fail(transport, 'invalid user record', 500)
    return {'email': out_email, 'id': uid, 'profile_completed': bool(rec.get('profile_completed') or False), 'token': token}


def _get_user(transport, email):
    try:
        rec = _unwrap(_call_db(transport, 'get_user_by_email', {'email': email}))
    except Exception:
        return None
    if isinstance(rec, dict) and rec.get('id') is not None and not rec.get('error'):
        return rec
    return None


def handle(inputs=None, transport=None, *args, **kwargs):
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
        _fail(transport, 'unknown action', 400)
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not email.strip() or '@' not in email.strip() or not isinstance(password, str) or not password:
        if action == 'login':
            return _invalid(transport)
        _fail(transport, 'invalid credentials', 400)
    email = email.strip().lower()
    if action == 'register':
        existing = _get_user(transport, email)
        if existing is not None:
            _fail(transport, 'email already registered', 409)
        try:
            created = _unwrap(_call_db(transport, 'create_user', {'email': email, 'password_hash': _hash_password(password)}))
        except ApiError:
            raise
        except Exception as e:
            if _is_duplicate(e):
                _fail(transport, 'email already registered', 409)
            _fail(transport, 'database error', 500)
        if not isinstance(created, dict) or created.get('id') is None:
            err = str(created.get('error') or created.get('message') or '') if isinstance(created, dict) else ''
            if _is_duplicate(err):
                _fail(transport, 'email already registered', 409)
            _fail(transport, 'database error', 500)
        if created.get('error'):
            _fail(transport, 'database error', 500)
        return _result(created, email, transport)
    # login: narrow lookup handling; any not-found/empty/error from
    # get_user_by_email and any password mismatch -> identical explicit 401,
    # returned/raised before token creation, no unhandled exception.
    try:
        user = _unwrap(_call_db(transport, 'get_user_by_email', {'email': email}))
    except Exception:
        return _invalid(transport)
    if not isinstance(user, dict) or not user or user.get('id') is None or user.get('error'):
        return _invalid(transport)
    if not user.get('password_hash'):
        return _invalid(transport)
    try:
        int(user.get('id'))
    except Exception:
        return _invalid(transport)
    if not _verify_password(password, user.get('password_hash')):
        return _invalid(transport)
    return _result(user, email, transport)
