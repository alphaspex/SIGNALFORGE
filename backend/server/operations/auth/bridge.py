import os

# TitanKron operations bridge for auth capability.
# Defines incoming HTTP routes, outbound DB bridges, validation/auth rules, and CORS.
# No raw SQL, no database drivers, no imports of other server.* modules.

FRONTEND_ORIGIN = os.environ.get('FRONTEND_ORIGIN')
CORS_ALLOWED_ORIGIN = FRONTEND_ORIGIN
CORS_ALLOW_HEADERS = ['Authorization', 'Content-Type']
CORS_ALLOW_METHODS = ['GET', 'POST', 'OPTIONS']
CORS_ORIGIN = FRONTEND_ORIGIN


def _inputs_dict(inputs):
    if isinstance(inputs, dict):
        body = inputs.get('body') if isinstance(inputs.get('body'), dict) else {}
        merged = dict(body)
        for k, v in inputs.items():
            if k != 'body':
                merged[k] = v
        return merged
    return {}


def _field(inputs, name):
    data = _inputs_dict(inputs)
    if name in data and data[name] is not None:
        return data[name]
    if isinstance(inputs, dict) and isinstance(inputs.get('body'), dict):
        return inputs['body'].get(name)
    return None


def _is_non_empty_string(value):
    return isinstance(value, str) and value.strip() != ''


def _is_validish_email(value):
    if not _is_non_empty_string(value):
        return False
    v = value.strip()
    if '@' not in v or v.startswith('@') or v.endswith('@'):
        return False
    local, _, domain = v.partition('@')
    if not local or not domain or '.' not in domain:
        return False
    if domain.startswith('.') or domain.endswith('.'):
        return False
    if ' ' in v:
        return False
    return True


def get_cors_origin(inputs, transport):
    origin = os.environ.get('FRONTEND_ORIGIN')
    if not origin:
        return (True, '')
    headers = {}
    if isinstance(inputs, dict):
        headers = inputs.get('headers') if isinstance(inputs.get('headers'), dict) else {}
    req_origin = headers.get('Origin') or headers.get('origin')
    if req_origin and req_origin != origin:
        return (False, 'origin not allowed')
    return (True, '')


def cors_headers(inputs, transport):
    origin = os.environ.get('FRONTEND_ORIGIN')
    if not origin:
        return (True, '')
    return (True, '')


def handle_cors_preflight(inputs, transport):
    # OPTIONS preflight for auth routes: allow only FRONTEND_ORIGIN (no wildcard if unset),
    # allow Authorization/Content-Type headers. Non-OPTIONS requests pass through.
    method = None
    if isinstance(inputs, dict):
        method = inputs.get('method') or inputs.get('_method')
        headers = inputs.get('headers') if isinstance(inputs.get('headers'), dict) else {}
        if not method:
            method = headers.get('X-HTTP-Method') or headers.get('x-http-method')
    if method and str(method).upper() != 'OPTIONS':
        return (True, '')
    ok, err = get_cors_origin(inputs, transport)
    if not ok:
        return (False, err)
    return (True, '')


def validate_register(inputs, transport):
    # role is forced to member in logic; any client-supplied role is ignored/stripped there.
    name = _field(inputs, 'name')
    email = _field(inputs, 'email')
    password = _field(inputs, 'password')
    if not _is_non_empty_string(name):
        return (False, 'name is required')
    if not _is_non_empty_string(email):
        return (False, 'email is required')
    if not _is_validish_email(email):
        return (False, 'email is invalid')
    if not _is_non_empty_string(password):
        return (False, 'password is required')
    if len(password) < 6:
        return (False, 'password must be at least 6 characters')
    return (True, '')


def validate_login(inputs, transport):
    email = _field(inputs, 'email')
    password = _field(inputs, 'password')
    if not _is_non_empty_string(email):
        return (False, 'email is required')
    if not _is_non_empty_string(password):
        return (False, 'password is required')
    return (True, '')


def validate_me(inputs, transport):
    return require_auth(inputs, transport)


def require_auth(inputs, transport):
    auth = _field(inputs, 'Authorization')
    if not auth and isinstance(inputs, dict):
        headers = inputs.get('headers') if isinstance(inputs.get('headers'), dict) else {}
        auth = headers.get('Authorization') or headers.get('authorization')
    if not _is_non_empty_string(auth):
        return (False, 'Authorization Bearer token required')
    parts = auth.strip().split(None, 1)
    if len(parts) != 2 or parts[0].lower() != 'bearer' or not parts[1].strip():
        return (False, 'Authorization Bearer token required')
    return (True, '')


def json_error(inputs, transport):
    return (True, '')


ROUTES = [
    {
        'path': '/api/auth/register',
        'method': 'POST',
        'route_id': 'auth_register',
        'action': 'auth_register',
        'auth': 'public',
        'rules': [
            {'fn': 'handle_cors_preflight'},
            {'fn': 'validate_register'},
            {'field': 'name', 'required': True, 'type': 'string', 'non_empty': True},
            {'field': 'email', 'required': True, 'type': 'string', 'non_empty': True, 'format': 'email'},
            {'field': 'password', 'required': True, 'type': 'string', 'non_empty': True, 'min_length': 6},
            {'field': 'role', 'forced': 'member', 'ignore_client_value': True},
        ],
    },
    {
        'path': '/api/auth/login',
        'method': 'POST',
        'route_id': 'auth_login',
        'action': 'auth_login',
        'auth': 'public',
        'rules': [
            {'fn': 'handle_cors_preflight'},
            {'fn': 'validate_login'},
            {'field': 'email', 'required': True, 'type': 'string', 'non_empty': True},
            {'field': 'password', 'required': True, 'type': 'string', 'non_empty': True},
        ],
    },
    {
        'path': '/api/me',
        'method': 'GET',
        'route_id': 'auth_me',
        'action': 'auth_me',
        'auth': 'bearer_required',
        'rules': [
            {'fn': 'handle_cors_preflight'},
            {'fn': 'require_auth'},
            {'fn': 'validate_me'},
            {'field': 'Authorization', 'required': True, 'type': 'string', 'header': 'Authorization', 'scheme': 'Bearer', 'on_missing_status': 401},
        ],
    },
]

OUTBOUND_BRIDGES = [
    'db/users.create_user',
    'db/users.get_by_email',
    'db/users.get_by_id',
    'db/users.exists_by_email',
    'db/sessions.create_session',
    'db/sessions.get_by_token_hash',
    'db/sessions.delete_expired',
]

RULES = [
    {'fn': 'handle_cors_preflight'},
    {'fn': 'get_cors_origin'},
    {'fn': 'cors_headers'},
    {'fn': 'json_error'},
    {'route_id': 'auth_register', 'rules': [{'fn': 'validate_register'}, {'field': 'name', 'required': True, 'type': 'string', 'non_empty': True}, {'field': 'email', 'required': True, 'type': 'string', 'non_empty': True, 'format': 'email'}, {'field': 'password', 'required': True, 'type': 'string', 'non_empty': True, 'min_length': 6}, {'field': 'role', 'forced': 'member', 'ignore_client_value': True}]},
    {'route_id': 'auth_login', 'rules': [{'fn': 'validate_login'}, {'field': 'email', 'required': True, 'type': 'string', 'non_empty': True}, {'field': 'password', 'required': True, 'type': 'string', 'non_empty': True}]},
    {'route_id': 'auth_me', 'rules': [{'fn': 'require_auth'}, {'fn': 'validate_me'}, {'field': 'Authorization', 'required': True, 'type': 'string', 'header': 'Authorization', 'scheme': 'Bearer', 'on_missing_status': 401}]},
    {'cors': {'allowed_origin_env': 'FRONTEND_ORIGIN', 'wildcard_if_unset': False, 'allow_methods': CORS_ALLOW_METHODS, 'allow_headers': CORS_ALLOW_HEADERS, 'handle_options_preflight': True}},
    {'error_format': {'type': 'object', 'shape': {'error': 'string'}}},
]
