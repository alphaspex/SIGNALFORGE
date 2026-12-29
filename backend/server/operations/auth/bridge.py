import os

FEEDS = 'operations/auth'
OUTBOUND_BRIDGES = ['db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_register', 'method': 'POST', 'path': '/api/auth/register', 'action': 'register', 'auth': 'none'}, {'route_id': 'auth_login', 'method': 'POST', 'path': '/api/auth/login', 'action': 'login', 'auth': 'none'}]
RULES = [
    "auth=none for both auth_register and auth_login: no Authorization header required",
    "POST /api/auth/register (auth_register, action=register) and POST /api/auth/login (auth_login, action=login) only; no other routes",
    "Validate email and password present and non-empty else 400; logic normalizes email lowercase/trim",
    "Passwords hashed in logic with salted hashlib.pbkdf2_hmac, stored only as password_hash to db/users create_user; never accept password_hash from client and never return password_hash in any response",
    "Register rejects duplicate email with 409 via db/users get_user_by_email before create_user",
    "Login verifies hash constant-time via db/users get_user_by_email; invalid credentials return generic 401",
    "Login invalid credentials (wrong password, unknown email, any AuthError/credential-verification exception from logic) MUST map to 401 {error:'Invalid credentials'} via BridgeError(401), NEVER 500 'AuthError: Invalid credentials'; logic returns structured {ok:false,status:401,error:'Invalid credentials'} for login failures and bridge converts it to BridgeError(401); login validation failures map to 400 structured, not 500",
    "Token issued by logic signed with secret read lazily from os.environ JWT_SECRET fallback AUTH_SECRET (+TOKEN_SECRET/AUTH_TOKEN_SECRET/SECRET_KEY fallback dev), containing user_id, with expiry",
    'Outbound bridges only ["db/users"]; allowed_callers []',
    "NEVER return {error,status,status_code} as success outputs: logic and bridge raise typed errors (400/401/409/500) for error paths; success returns exactly {email,profile_filled,token,user_id}",
    "DB transport unwrap must handle outputs/result/data envelopes and call_db/call/invoke variants; register sends password_hash not password to create_user, login sends email to get_user_by_email",
]


class BridgeError(Exception):
    def __init__(self, status_code=500, message='Internal server error'):
        if isinstance(status_code, str) and isinstance(message, int):
            status_code, message = message, status_code
        try:
            code = int(status_code)
        except Exception:
            code = 500
        self.status_code = code
        self.status = code
        self.message = str(message) if message else 'Internal server error'
        super().__init__(self.message)


def validate_credentials(inputs, transport):
    if not isinstance(inputs, dict):
        raise BridgeError(400, 'email and password are required')
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password.strip():
        raise BridgeError(400, 'email and password are required')
    return (True, '')


def _strip_password_hash(value):
    if isinstance(value, dict):
        return {k: _strip_password_hash(v) for k, v in value.items() if k not in ('password_hash', 'passwordHash', 'hash')}
    if isinstance(value, list):
        return [_strip_password_hash(v) for v in value]
    return value


def _load_logic_handle():
    import importlib.util
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, 'logic.py')
    spec = importlib.util.spec_from_file_location('_auth_logic', path)
    if spec is None or spec.loader is None:
        raise BridgeError(500, 'logic not available')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.handle


def _to_bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    if isinstance(v, str):
        return v.strip().lower() in ('true', '1', 'yes', 'y', 't')
    return bool(v)


def _unwrap_success(result):
    while isinstance(result, dict):
        unwrapped = None
        for key in ('outputs', 'output', 'result', 'data'):
            if key in result and isinstance(result[key], dict):
                unwrapped = result[key]
                break
        if unwrapped is None:
            break
        result = unwrapped
    return result


def handle(*args, **kwargs):
    inputs = {}
    transport = None
    action = None
    if 'inputs' in kwargs and isinstance(kwargs.get('inputs'), dict):
        inputs = kwargs.get('inputs') or {}
    if 'transport' in kwargs:
        transport = kwargs.get('transport')
    if 'action' in kwargs:
        action = kwargs.get('action')
    if args:
        if len(args) == 1 and isinstance(args[0], dict):
            if not inputs:
                inputs = args[0]
        elif len(args) == 2:
            if isinstance(args[0], str):
                action = args[0]
                if isinstance(args[1], dict):
                    inputs = args[1]
            else:
                inputs = args[0] if isinstance(args[0], dict) else {}
                transport = args[1]
        elif len(args) >= 3:
            if isinstance(args[0], str):
                action = args[0]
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
    _sources = []
    def _add_source(src):
        if src is None:
            return
        if any(src is s for s in _sources):
            return
        _sources.append(src)
        for _nk in ('transport_ctx', 'ctx', 'context', 'request'):
            _nested = _get_val(src, _nk)
            if _nested is not None and not callable(_nested):
                if not any(_nested is s for s in _sources):
                    _sources.append(_nested)
    _add_source(transport)
    for _kwk in ('transport_ctx', 'ctx', 'context', 'request', 'transport'):
        if _kwk in kwargs:
            _add_source(kwargs.get(_kwk))
    _candidates = []
    _candidates.append(action)
    _candidates.append(inputs.get('action'))
    _candidates.append(inputs.get('route_id'))
    for _src in _sources:
        _candidates.append(_get_val(_src, 'action'))
    for _src in _sources:
        _candidates.append(_get_val(_src, 'route_id'))
    for _src in _sources:
        _candidates.append(_get_val(_src, 'route'))
        _candidates.append(_get_val(_src, 'operation'))
    for _src in _sources:
        _candidates.append(_get_val(_src, 'path'))
    resolved_action = None
    for _cand in _candidates:
        _norm = _normalize_action(_cand)
        if _norm is not None:
            resolved_action = _norm
            break
    ok, err = validate_credentials(inputs, transport)
    if not ok:
        raise BridgeError(400, err or 'email and password are required')
    if resolved_action is None:
        raise BridgeError(400, 'Unknown action')
    try:
        logic_handle = _load_logic_handle()
    except BridgeError:
        raise
    except Exception as e:
        raise BridgeError(500, str(e) or 'Internal server error') from e
    logic_transport = transport
    if isinstance(transport, dict):
        logic_transport = dict(transport)
        logic_transport['action'] = resolved_action
    elif transport is None:
        _found = None
        for _kwk in ('transport_ctx', 'ctx', 'context', 'request', 'transport'):
            if isinstance(kwargs.get(_kwk), dict):
                _found = kwargs.get(_kwk)
                break
        if isinstance(_found, dict):
            logic_transport = dict(_found)
            logic_transport['action'] = resolved_action
        else:
            logic_transport = {'action': resolved_action}
    else:
        try:
            setattr(transport, 'action', resolved_action)
        except Exception:
            pass
    try:
        result = logic_handle(resolved_action, inputs, logic_transport)
    except BridgeError as be:
        if resolved_action == 'login':
            _be_code = getattr(be, 'status_code', None)
            _be_msg = str(getattr(be, 'message', '') or str(be) or '')
            if _be_code == 401 or 'invalid credential' in _be_msg.lower():
                raise BridgeError(401, 'Invalid credentials') from be
            if _be_code == 400:
                raise BridgeError(400, _be_msg or 'Invalid credentials') from be
        raise
    except Exception as e:
        code = getattr(e, 'status_code', None)
        if code is None:
            code = getattr(e, 'status', None)
        try:
            code_int = int(code) if code is not None else None
        except Exception:
            code_int = None
        msg = getattr(e, 'message', None) or str(e) or 'Internal server error'
        if resolved_action == 'login' and (type(e).__name__ == 'AuthError' or 'invalid credential' in str(e).lower() or 'invalid credential' in str(getattr(e, 'message', '')).lower() or getattr(e, 'status_code', None) == 401 or getattr(e, 'status', None) == 401):
            raise BridgeError(401, 'Invalid credentials') from e
        if resolved_action == 'login' and code_int == 400:
            raise BridgeError(400, msg) from e
        if resolved_action == 'login' and code_int == 401:
            raise BridgeError(401, 'Invalid credentials') from e
        if code_int is not None:
            raise BridgeError(code_int, msg) from e
        raise BridgeError(500, msg) from e
    if isinstance(result, dict) and (result.get('ok') is False or any(k in result for k in ('error', 'status', 'status_code'))):
        raw_code = result.get('status_code') or result.get('status') or 500
        try:
            code_int = int(raw_code)
        except Exception:
            code_int = 500
        err_msg = result.get('error') or result.get('message') or 'error'
        if resolved_action == 'login':
            if code_int == 401 or 'invalid credential' in str(err_msg).lower():
                raise BridgeError(401, 'Invalid credentials')
            if code_int == 400:
                raise BridgeError(400, err_msg)
            if result.get('ok') is False and code_int == 500 and 'invalid credential' in str(err_msg).lower():
                raise BridgeError(401, 'Invalid credentials')
        raise BridgeError(code_int, err_msg)
    result = _unwrap_success(result)
    if isinstance(result, dict) and (result.get('ok') is False or any(k in result for k in ('error', 'status', 'status_code'))) and not any(k in result for k in ('email', 'token', 'user_id')):
        raw_code = result.get('status_code') or result.get('status') or 500
        try:
            code_int = int(raw_code)
        except Exception:
            code_int = 500
        err_msg = result.get('error') or result.get('message') or 'error'
        if resolved_action == 'login':
            if code_int == 401 or 'invalid credential' in str(err_msg).lower():
                raise BridgeError(401, 'Invalid credentials')
            if code_int == 400:
                raise BridgeError(400, err_msg)
        raise BridgeError(code_int, err_msg)
    result = _strip_password_hash(result)
    if not isinstance(result, dict):
        raise BridgeError(500, 'invalid auth response')
    required = ('email', 'profile_filled', 'token', 'user_id')
    if any(k not in result for k in required):
        raise BridgeError(500, 'invalid auth response')
    email = result.get('email')
    token = result.get('token')
    user_id_raw = result.get('user_id')
    if isinstance(user_id_raw, bool):
        raise BridgeError(500, 'invalid auth response')
    try:
        user_id = int(user_id_raw)
    except Exception:
        raise BridgeError(500, 'invalid auth response')
    if not isinstance(email, str) or not email.strip() or not isinstance(token, str) or not token.strip():
        raise BridgeError(500, 'invalid auth response')
    profile_filled = _to_bool(result.get('profile_filled'))
    return {'email': email, 'profile_filled': profile_filled, 'token': token, 'user_id': user_id}
