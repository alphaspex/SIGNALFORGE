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
    "Token issued by logic signed with secret read lazily from os.environ JWT_SECRET fallback AUTH_SECRET, containing user_id, with expiry",
    'Outbound bridges only ["db/users"]; allowed_callers []',
]


def validate_credentials(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'email and password are required')
    email = inputs.get('email')
    password = inputs.get('password')
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password.strip():
        return (False, 'email and password are required')
    return (True, '')


def _strip_password_hash(value):
    if isinstance(value, dict):
        return {k: _strip_password_hash(v) for k, v in value.items() if k not in ('password_hash', 'passwordHash')}
    if isinstance(value, list):
        return [_strip_password_hash(v) for v in value]
    return value


def _load_logic_handle():
    import importlib.util
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, 'logic.py')
    spec = importlib.util.spec_from_file_location('_auth_logic', path)
    if spec is None or spec.loader is None:
        raise RuntimeError('logic not available')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.handle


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
    if not action:
        action = inputs.get('action') or inputs.get('route_id')
    route_map = {'auth_register': 'register', 'auth_login': 'login'}
    if isinstance(action, str) and action in route_map:
        action = route_map[action]
    ok, err = validate_credentials(inputs, transport)
    if not ok:
        return {'error': err, 'status': 400, 'status_code': 400}
    logic_handle = _load_logic_handle()
    result = logic_handle(action, inputs, transport)
    return _strip_password_hash(result)
