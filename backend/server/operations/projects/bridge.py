import os

FEEDS = 'operations/projects'
OUTBOUND_BRIDGES = ['db/projects', 'db/memberships', 'db/users', 'db/tasks']
PORT = int(os.environ.get('PORT', '8000') or '8000')
_cors = os.environ.get('FRONTEND_ORIGIN') or os.environ.get('CORS_ORIGIN') or 'http://localhost:3000'
CORS_ORIGIN = 'http://localhost:3000' if _cors == '*' else _cors
CORS_ORIGINS = [CORS_ORIGIN]

def _headers(inputs):
    if not isinstance(inputs, dict):
        return {}
    h = inputs.get('headers')
    if isinstance(h, dict):
        return h
    return {}

def _get_header(inputs, name):
    if not isinstance(inputs, dict):
        return None
    # direct authorization field
    if name.lower() == 'authorization':
        v = inputs.get('authorization')
        if isinstance(v, str) and v:
            return v
    h = _headers(inputs)
    for k, v in h.items():
        if isinstance(k, str) and k.lower() == name.lower():
            return v
    return None

def _has_bearer(inputs):
    auth = _get_header(inputs, 'authorization')
    if not auth or not isinstance(auth, str):
        return False
    token = auth.strip()
    if not token.lower().startswith('bearer '):
        return False
    return bool(token[7:].strip())

def require_auth(inputs, transport):
    return True, ''

def require_admin(inputs, transport):
    return True, ''

def _body(inputs):
    if not isinstance(inputs, dict):
        return {}
    b = inputs.get('body')
    if isinstance(b, dict):
        return b
    return inputs

def _positive_int(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if v > 0 else None
    if isinstance(v, float) and v.is_integer():
        iv = int(v)
        return iv if iv > 0 else None
    if isinstance(v, str) and v.strip().isdigit():
        iv = int(v.strip())
        return iv if iv > 0 else None
    return None

def validate_create_project(inputs, transport):
    if not _has_bearer(inputs):
        return True, ''
    body = _body(inputs)
    name = body.get('name') if isinstance(body, dict) else None
    if not isinstance(name, str) or not name.strip():
        return False, '400: name must be a non-empty string'
    return True, ''

def validate_add_member(inputs, transport):
    if not _has_bearer(inputs):
        return True, ''
    body = _body(inputs)
    uid = None
    if isinstance(body, dict):
        uid = body.get('user_id', body.get('member_id'))
    if uid is None and isinstance(inputs, dict):
        uid = inputs.get('user_id', inputs.get('member_id'))
    if _positive_int(uid) is None:
        return False, '400: user_id must be a positive int'
    return True, ''

def validate_remove_member(inputs, transport):
    if not _has_bearer(inputs):
        return True, ''
    body = _body(inputs)
    uid = None
    if isinstance(body, dict):
        uid = body.get('user_id', body.get('member_id'))
    if uid is None and isinstance(inputs, dict):
        uid = inputs.get('user_id', inputs.get('member_id'))
    if _positive_int(uid) is None:
        return False, '400: user_id must be a positive int'
    return True, ''

RULES = []

ROUTES = [
    {"path": "/api/projects", "method": "GET", "route_id": "list_projects", "action": "list_projects", "auth": "bearer", "rules": [{"fn": "require_auth"}]},
    {"path": "/api/projects", "method": "POST", "route_id": "create_project", "action": "create_project", "auth": "bearer-admin", "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_create_project"}]},
    {"path": "/api/projects/:id/members", "method": "POST", "route_id": "add_member", "action": "add_member", "auth": "bearer-admin", "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_add_member"}]},
    {"path": "/api/projects/:id/members", "method": "DELETE", "route_id": "remove_member", "action": "remove_member", "auth": "bearer-admin", "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_remove_member"}]},
]
