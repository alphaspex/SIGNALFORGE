import os
import hashlib
import hmac
import base64
import json
import time
import inspect


class AuthError(Exception):
    def __init__(self, message, status_code=500):
        super().__init__(message)
        self.message = str(message) if message else 'Internal server error'
        self.status_code = int(status_code)
        self.status = self.status_code


def _b64url(data):
    return base64.urlsafe_b64encode(data).decode('utf-8').rstrip('=')


def _normalize_email(email):
    return email.strip().lower()


def _to_bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, int):
        return bool(v)
    if isinstance(v, float):
        return bool(v)
    if isinstance(v, str):
        return v.strip().lower() in ('true', '1', 'yes', 'y', 't')
    return bool(v)


def _hash_password(password):
    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"pbkdf2_sha256$100000${salt.hex()}${derived.hex()}"


def _verify_password(password, stored):
    try:
        if not isinstance(password, str) or not isinstance(stored, str):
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
    secret = None
    for name in ('JWT_SECRET', 'AUTH_SECRET', 'TOKEN_SECRET', 'AUTH_TOKEN_SECRET', 'SECRET_KEY'):
        try:
            v = os.environ.get(name)
        except Exception:
            v = None
        if v:
            secret = v
            break
    if not secret:
        secret = 'dev-secret-change-me'
    uid = int(user_id)
    now = int(time.time())
    header = {'alg': 'HS256', 'typ': 'JWT'}
    payload = {'sub': str(uid), 'user_id': uid, 'email': str(email), 'iat': now, 'exp': now + 7 * 24 * 3600}
    header_b64 = _b64url(json.dumps(header, separators=(',', ':')).encode('utf-8'))
    payload_b64 = _b64url(json.dumps(payload, separators=(',', ':')).encode('utf-8'))
    signing_input = f"{header_b64}.{payload_b64}"
    signature = hmac.new(str(secret).encode('utf-8'), signing_input.encode('utf-8'), hashlib.sha256).digest()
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
        # Error envelope check before unwrapping plain row, but allow wrapper keys to be unwrapped first if they contain row
        has_row_id = any(k in result for k in ('id', 'user_id', 'userId', 'email'))
        # If wrapper keys present, unwrap recursively (handles nested outputs inside result etc)
        for key in ('outputs', 'output', 'result', 'data', 'user', 'row', 'record', 'item', 'value'):
            if key in result and isinstance(result[key], (dict, list)):
                # Avoid unwrapping if this dict itself looks like a plain row and wrapper is itself? Still unwrap per spec.
                return _unwrap(result[key])
        if not has_row_id and any(k in result for k in ('error', 'status_code', 'status')):
            msg = result.get('error') or result.get('message') or result.get('detail') or 'Database error'
            # status may be string like 'error'; include code if present
            code = result.get('status_code') or result.get('status')
            raise RuntimeError(f"{msg} ({code})" if code else str(msg))
        return result
    return result


def _resolve_callable(transport):
    if transport is None:
        return None
    if isinstance(transport, dict):
        for k in ('call_db', 'call', 'invoke', 'request', 'call_service'):
            fn = transport.get(k)
            if callable(fn):
                return fn
        return None
    for k in ('call_db', 'call', 'invoke', 'request', 'call_service'):
        fn = getattr(transport, k, None)
        if callable(fn):
            return fn
    if callable(transport):
        return transport
    return None


def _call_db(transport, action, payload):
    fn = _resolve_callable(transport)
    if not callable(fn):
        raise RuntimeError('call_db not available: transport has no callable call_db/call/invoke/request/call_service')
    # Try conventions in order, catching TypeError only to try next arity. Use signature hint if available to order but still try all on TypeError.
    attempts = [
        lambda: fn('db/users', action, payload),
        lambda: fn('db/users', action, inputs=payload),
        lambda: fn('db/users', action, payload=payload),
        lambda: fn(action, payload),
        lambda: fn('users', action, payload),
    ]
    # inspect.signature awareness: if fn accepts 2 positional params, try 2-arg first
    try:
        sig = inspect.signature(fn)
        params = [p for p in sig.parameters.values() if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)]
        has_var = any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in sig.parameters.values())
        if not has_var and len(params) == 2:
            attempts = [attempts[3], attempts[0], attempts[1], attempts[2], attempts[4]]
    except Exception:
        pass
    last_err = None
    for attempt in attempts:
        try:
            result = attempt()
            return _unwrap(result)
        except TypeError as e:
            last_err = e
            continue
    raise RuntimeError(f'call_db not available: {last_err}') from last_err


def _get_user_by_email(transport, email):
    try:
        row = _call_db(transport, 'get_user_by_email', {'email': email})
    except Exception:
        return None
    if row is None:
        return None
    if isinstance(row, dict) and not row:
        return None
    return row


def _coerce_user_id(row):
    if not isinstance(row, dict):
        return None
    raw = row.get('id')
    if raw is None:
        raw = row.get('user_id')
    if raw is None:
        raw = row.get('userId')
    if raw is None:
        return None
    try:
        return int(raw)
    except Exception:
        return None


def handle(*args, **kwargs):
    action = None
    try:
        inputs = {}
        transport = None
        explicit_action = None
        if 'inputs' in kwargs:
            inputs = kwargs.get('inputs') or {}
        if 'transport' in kwargs:
            transport = kwargs.get('transport')
        if 'action' in kwargs:
            explicit_action = kwargs.get('action')
        if args:
            if len(args) == 1:
                if isinstance(args[0], dict):
                    if not inputs:
                        inputs = args[0]
                else:
                    if transport is None:
                        transport = args[0]
            elif len(args) == 2:
                if isinstance(args[0], str):
                    explicit_action = args[0]
                    if isinstance(args[1], dict):
                        inputs = args[1]
                else:
                    inputs = args[0] if isinstance(args[0], dict) else {}
                    transport = args[1]
            elif len(args) >= 3:
                if isinstance(args[0], str):
                    explicit_action = args[0]
                inputs = args[1] if isinstance(args[1], dict) else {}
                transport = args[2]
        if not isinstance(inputs, dict):
            inputs = {}
        inputs = {k: v for k, v in inputs.items() if k not in ('password_hash', 'passwordHash', 'hash')}
        def _normalize_action(value):
            if not isinstance(value, str):
                return None
            v = value.strip()
            if not v:
                return None
            if v in ('register', 'login'):
                return v
            if v == 'auth_register':
                return 'register'
            if v == 'auth_login':
                return 'login'
            p = v.split('?', 1)[0].split('#', 1)[0].strip()
            if p.rstrip('/') == '/api/auth/register':
                return 'register'
            if p.rstrip('/') == '/api/auth/login':
                return 'login'
            if p.startswith('/api/auth/register'):
                return 'register'
            if p.startswith('/api/auth/login'):
                return 'login'
            return None
        def _get_val(obj, key):
            if obj is None:
                return None
            if isinstance(obj, dict):
                return obj.get(key)
            return getattr(obj, key, None)
        _transport_sources = []
        if transport is not None:
            _transport_sources.append(transport)
            for _nk in ('transport_ctx', 'ctx', 'context', 'request'):
                _nested = _get_val(transport, _nk)
                if isinstance(_nested, dict):
                    _transport_sources.append(_nested)
                elif _nested is not None and not callable(_nested):
                    _transport_sources.append(_nested)
        _candidates = []
        if isinstance(explicit_action, str):
            _candidates.append(explicit_action)
        _candidates.append(inputs.get('action'))
        for _src in _transport_sources:
            _candidates.append(_get_val(_src, 'action'))
        _candidates.append(inputs.get('route_id'))
        for _src in _transport_sources:
            _candidates.append(_get_val(_src, 'route_id'))
        for _src in _transport_sources:
            _candidates.append(_get_val(_src, 'route'))
            _candidates.append(_get_val(_src, 'operation'))
        for _src in _transport_sources:
            _candidates.append(_get_val(_src, 'path'))
        action = None
        for _cand in _candidates:
            _norm = _normalize_action(_cand)
            if _norm is not None:
                action = _norm
                break
        if action not in ('register', 'login'):
            raise AuthError('Unknown action', 400)
        email_raw = inputs.get('email')
        password = inputs.get('password')
        if not isinstance(email_raw, str) or not isinstance(password, str) or not email_raw.strip() or not password.strip():
            if action == 'login':
                return {'ok': False, 'status': 400, 'error': 'email and password are required'}
            raise AuthError('email and password are required', 400)
        email = _normalize_email(email_raw)
        if '@' not in email or '.' not in email.split('@', 1)[1]:
            if action == 'login':
                return {'ok': False, 'status': 400, 'error': 'Invalid email'}
            raise AuthError('Invalid email', 400)
        if action == 'register':
            existing = _get_user_by_email(transport, email)
            if isinstance(existing, dict) and _coerce_user_id(existing) is not None:
                raise AuthError('Email already registered', 409)
            password_hash = _hash_password(password)
            created = _call_db(transport, 'create_user', {'email': email, 'password_hash': password_hash})
            if not isinstance(created, dict) or not created:
                raise AuthError('Failed to create user', 500)
            user_id = _coerce_user_id(created)
            if user_id is None:
                raise AuthError('Failed to create user: missing user id', 500)
            email_out = str(created.get('email') or email)
            profile_filled = _to_bool(created.get('profile_filled', False))
            token = _issue_token(user_id, email_out)
            if not token:
                raise AuthError('Failed to issue token', 500)
            return {'email': email_out, 'profile_filled': profile_filled, 'token': token, 'user_id': int(user_id)}
        else:
            try:
                row = _get_user_by_email(transport, email)
                if not isinstance(row, dict) or not row:
                    return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
                user_id = _coerce_user_id(row)
                if user_id is None:
                    return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
                stored = row.get('password_hash') or row.get('passwordHash')
                if not stored or not _verify_password(password, stored):
                    return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
                email_out = str(row.get('email') or email)
                profile_filled = _to_bool(row.get('profile_filled', False))
                token = _issue_token(user_id, email_out)
                if not token:
                    return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
                return {'email': email_out, 'profile_filled': profile_filled, 'token': token, 'user_id': int(user_id)}
            except AuthError as _e:
                _msg = getattr(_e, 'message', None) or str(_e)
                if getattr(_e, 'status_code', None) == 400 or 'required' in _msg or 'invalid email' in _msg.lower():
                    return {'ok': False, 'status': 400, 'error': str(_msg)}
                return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
            except Exception:
                return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
    except AuthError as e:
        if action == 'login':
            _msg = getattr(e, 'message', None) or str(e)
            if getattr(e, 'status_code', None) == 400 or 'required' in _msg or 'invalid email' in _msg.lower():
                return {'ok': False, 'status': 400, 'error': str(_msg)}
            return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
        raise
    except Exception as e:
        if action == 'login':
            _msg = str(e) or 'Internal server error'
            _low = _msg.lower()
            if 'required' in _low or 'invalid email' in _low:
                return {'ok': False, 'status': 400, 'error': _msg}
            return {'ok': False, 'status': 401, 'error': 'Invalid credentials'}
        raise AuthError(str(e) or 'Internal server error', 500) from e
