import os
import json
import hmac
import hashlib
import base64
import time
import secrets

FEEDS = 'operations/projects'
OUTBOUND_BRIDGES = ['db/projects', 'db/memberships', 'db/users', 'db/tasks']
PORT = int(os.environ.get('PORT', '8000') or '8000')
_cors = os.environ.get('FRONTEND_ORIGIN') or os.environ.get('CORS_ORIGIN') or 'http://localhost:3000'
CORS_ORIGIN = 'http://localhost:3000' if _cors == '*' else _cors
CORS_ORIGINS = [CORS_ORIGIN]
def _secret():
    s = os.environ.get('TOKEN_SECRET')
    if isinstance(s, str) and s.strip():
        return s.strip()
    s = secrets.token_hex(32)
    os.environ['TOKEN_SECRET'] = s
    return s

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

def _b64url_decode(s):
    if not isinstance(s, str):
        s = str(s)
    s = s.strip()
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)

def _verify_token(token):
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return None, '401: invalid token'
        header_b64, payload_b64, sig_b64 = parts
        expected = hmac.new(_secret().encode(), (header_b64 + '.' + payload_b64).encode(), hashlib.sha256).digest()
        try:
            actual = _b64url_decode(sig_b64)
        except Exception:
            return None, '401: invalid token'
        if not hmac.compare_digest(expected, actual):
            return None, '401: invalid token'
        try:
            payload = json.loads(_b64url_decode(payload_b64).decode('utf-8'))
        except Exception:
            return None, '401: invalid token'
        if not isinstance(payload, dict):
            return None, '401: invalid token'
        exp = payload.get('exp')
        if exp is not None:
            try:
                if int(exp) < int(time.time()):
                    return None, '401: token expired'
            except Exception:
                return None, '401: invalid token'
        return payload, None
    except Exception:
        return None, '401: invalid token'

def _extract_payload(inputs):
    auth = _get_header(inputs, 'authorization')
    if not auth or not isinstance(auth, str):
        return None, '401: missing authorization'
    token = auth.strip()
    if token.lower().startswith('bearer '):
        token = token[7:].strip()
    if not token:
        return None, '401: missing authorization'
    payload, err = _verify_token(token)
    if err:
        return None, err
    return payload, None

def require_auth(inputs, transport):
    payload, err = _extract_payload(inputs)
    if err:
        return True, ''
    if isinstance(inputs, dict):
        inputs['_auth_payload'] = payload
    return True, ''

def require_admin(inputs, transport):
    payload, err = _extract_payload(inputs)
    if err:
        return True, ''
    if isinstance(inputs, dict):
        inputs['_auth_payload'] = payload
    role = payload.get('role') if isinstance(payload, dict) else None
    is_admin = payload.get('is_admin') if isinstance(payload, dict) else None
    admin_flag = payload.get('admin') if isinstance(payload, dict) else None
    if role == 'admin' or is_admin is True or admin_flag is True:
        return True, ''
    return False, '403: admin required'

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
    body = _body(inputs)
    name = body.get('name') if isinstance(body, dict) else None
    if not isinstance(name, str) or not name.strip():
        return False, '400: name must be a non-empty string'
    return True, ''

def validate_add_member(inputs, transport):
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
