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
            try:
                fn(msg, status)
            except TypeError:
                fn(msg)
        except Exception as e:
            s = getattr(e, 'status_code', None) or getattr(e, 'status', None) or getattr(e, 'http_status', None) or getattr(e, 'code', None)
            if s == status:
                raise
            raise ApiError(msg, status=status)
    raise ApiError(msg, status=status)


def _call_db(transport, action, payload):
    fn = transport.get('call_db') if isinstance(transport, dict) else getattr(transport, 'call_db', None)
    if fn is None:
        raise LookupError('database unavailable')
    return fn('users', action, payload)


def _is_not_found(text):
    s = str(text).lower()
    return any(x in s for x in ('not found', 'no rows', '404', 'does not exist', 'doesnt exist', 'no user', 'not exist', 'no record'))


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
    except ApiError:
        raise
    except Exception as e:
        if isinstance(e, (LookupError, KeyError)) or _is_not_found(e):
            return None
        _fail(transport, 'database error', 500)
    if rec is None:
        return None
    if isinstance(rec, dict):
        if rec.get('id') is not None and not rec.get('error'):
            return rec
        err = str(rec.get('error') or rec.get('message') or '')
        if not rec or _is_not_found(err):
            return None
        if err:
            _fail(transport, 'database error', 500)
        return None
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
        _fail(transport, 'unknown action', 400)
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not email.strip() or '@' not in email.strip() or not isinstance(password, str) or not password:
        if action == 'login':
            raise ApiError('invalid credentials', status=401)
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
    # login: defensive guard BEFORE any access on user record
    try:
        user = _unwrap(_get_user(transport, email))
    except ApiError as e:
        if getattr(e, 'status', None) in (401, 404) or _is_not_found(e):
            raise ApiError('invalid credentials', status=401)
        raise ApiError('invalid credentials', status=401) if _is_not_found(getattr(e, 'message', e)) else e
    except Exception as e:
        if _is_not_found(e) or isinstance(e, (LookupError, KeyError)):
            raise ApiError('invalid credentials', status=401)
        raise ApiError('invalid credentials', status=401)
    if not isinstance(user, dict) or not user:
        raise ApiError('invalid credentials', status=401)
    uid = user.get('id')
    stored = user.get('password_hash')
    if uid is None or not stored:
        raise ApiError('invalid credentials', status=401)
    try:
        int(uid)
    except Exception:
        raise ApiError('invalid credentials', status=401)
    try:
        ok = _verify_password(password, stored)
    except Exception:
        ok = False
    if not ok:
        raise ApiError('invalid credentials', status=401)
    return _result(user, email, transport)
