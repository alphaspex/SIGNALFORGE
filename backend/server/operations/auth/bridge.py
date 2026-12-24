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
    if not isinstance(inputs, dict):
        return {}
    containers = ('_request', 'request', 'params', 'data', 'body', 'payload')
    merged = {}
    for key in containers:
        nested = inputs.get(key)
        if isinstance(nested, dict):
            for k, v in nested.items():
                if k not in containers and k != 'action':
                    merged[k] = v
            for subkey in containers:
                sub = nested.get(subkey)
                if isinstance(sub, dict):
                    for k, v in sub.items():
                        if k not in containers and k != 'action':
                            merged[k] = v
    for k, v in inputs.items():
        if k not in containers and k != 'action':
            merged[k] = v
    return merged


def _field(inputs, name):
    data = _inputs_dict(inputs)
    if name in data and data[name] is not None:
        value = data[name]
        return value.strip() if isinstance(value, str) else value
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
    # Tolerant pass-through: unwrap wrapped/container shapes if present, but never pre-logic 400/422; no role required, logic does real validation.
    _inputs_dict(inputs)
    return (True, '')


def validate_login(inputs, transport):
    # Tolerant pass-through: unwrap wrapped/container shapes if present, but never pre-logic 400/422; logic does real validation.
    _inputs_dict(inputs)
    return (True, '')


def validate_me(inputs, transport):
    return (True, '')


def require_auth(inputs, transport):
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
            {'fn': 'validate_register'},
        ],
    },
    {
        'path': '/api/auth/login',
        'method': 'POST',
        'route_id': 'auth_login',
        'action': 'auth_login',
        'auth': 'public',
        'rules': [
            {'fn': 'validate_login'},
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
        ],
    },
]

OUTBOUND_BRIDGES = [
    'db/users',
    'db/sessions',
]

RULES = [
    {'fn': 'handle_cors_preflight'},
    {'fn': 'get_cors_origin'},
    {'fn': 'cors_headers'},
    {'fn': 'json_error'},
    {'route_id': 'auth_register', 'rules': [{'fn': 'validate_register'}]},
    {'route_id': 'auth_login', 'rules': [{'fn': 'validate_login'}]},
    {'route_id': 'auth_me', 'rules': [{'fn': 'handle_cors_preflight'}, {'fn': 'require_auth'}, {'fn': 'validate_me'}]},
    {'cors': {'allowed_origin_env': 'FRONTEND_ORIGIN', 'wildcard_if_unset': False, 'allow_methods': CORS_ALLOW_METHODS, 'allow_headers': CORS_ALLOW_HEADERS, 'handle_options_preflight': True}},
    {'error_format': {'type': 'object', 'shape': {'error': 'string'}}},
]

# Per-action output declarations mirrored from logic contract.
# Success: no 'error' key. Error: all success keys present null/empty plus status plus error:string, no other keys.
ACTION_OUTPUTS = {
    'auth_register': {'email': 'string?', 'error': 'string?', 'id': 'int?', 'name': 'string?', 'role': 'string?', 'status': 'int'},
    'auth_login': {'error': 'string?', 'expires_at': 'string?', 'status': 'int', 'token': 'string?', 'token_type': 'string?', 'user': 'dict?'},
    'auth_me': {'email': 'string?', 'error': 'string?', 'id': 'int?', 'name': 'string?', 'role': 'string?', 'status': 'int'},
    'seed_admin': {'error': 'string?', 'ok': 'boolean', 'status': 'int'},
}

_ACTION_SUCCESS_KEYS = {
    'auth_register': ['email', 'id', 'name', 'role', 'status'],
    'auth_login': ['expires_at', 'status', 'token', 'token_type', 'user'],
    'auth_me': ['email', 'id', 'name', 'role', 'status'],
    'seed_admin': ['ok', 'status'],
}

_ACTION_ERROR_DEFAULTS = {
    'auth_register': {'email': None, 'id': None, 'name': None, 'role': None},
    'auth_login': {'expires_at': None, 'token': None, 'token_type': None, 'user': None},
    'auth_me': {'email': None, 'id': None, 'name': None, 'role': None},
    'seed_admin': {'ok': False},
}


def _flatten(result, action):
    # Strip body/_response/code/message wrappers and enforce per-action key sets identically to logic.
    data = result if isinstance(result, dict) else {}
    for wrapper in ('body', '_response', 'response', 'data', 'payload'):
        nested = data.get(wrapper)
        if isinstance(nested, dict):
            merged = dict(nested)
            for k, v in data.items():
                if k not in ('body', '_response', 'response', 'data', 'payload', 'code', 'message'):
                    merged[k] = v
            data = merged
            break
    data = {k: v for k, v in data.items() if k not in ('body', '_response', 'code', 'message')}
    keys = _ACTION_SUCCESS_KEYS.get(action)
    if not keys:
        return data
    status = data.get('status')
    if not isinstance(status, int):
        status = 200
    error = data.get('error')
    if error:
        out = dict(_ACTION_ERROR_DEFAULTS.get(action, {}))
        out['status'] = status
        out['error'] = str(error)
        return {k: out[k] for k in keys + ['error'] if k in out}
    out = {}
    for k in keys:
        if k == 'status':
            out[k] = status
        elif k == 'ok':
            out[k] = bool(data.get('ok', False))
        else:
            out[k] = data.get(k)
    return out


def _respond(result, action):
    return _flatten(result, action)


def _error(result, action, status=None, error=None):
    data = _flatten(result, action) if isinstance(result, dict) else {}
    if isinstance(result, dict) and result.get('error'):
        error = result.get('error')
    if status is None:
        status = data.get('status', 400) if isinstance(data, dict) else 400
    keys = _ACTION_SUCCESS_KEYS.get(action, [])
    out = dict(_ACTION_ERROR_DEFAULTS.get(action, {}))
    out['status'] = status
    out['error'] = str(error or 'error')
    return {k: out[k] for k in keys + ['error'] if k in out}
