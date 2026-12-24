import os

FEEDS = "operations/auth"
PORT = os.environ.get("PORT")
FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN")
CORS_ORIGIN = os.environ.get("CORS_ORIGIN")
ALLOWED_ORIGINS = [o for o in [FRONTEND_ORIGIN, CORS_ORIGIN, "http://localhost:5173", "http://127.0.0.1:5173"] if o]
CORS = {
    "preflight_action": "handle_cors_preflight",
    "allowed_origins_env": ["FRONTEND_ORIGIN", "CORS_ORIGIN"],
    "allowed_origins_fallback": ["http://localhost:5173", "http://127.0.0.1:5173"],
    "allow_any_origin": False,
}

OUTBOUND_BRIDGES = ["db/users"]


def _non_empty_string(value):
    return isinstance(value, str) and value.strip() != ""


def validate_register(inputs, transport):
    inputs = inputs or {}
    for field in ("name", "email", "password"):
        if not _non_empty_string(inputs.get(field)):
            return (False, f"{field} is required and must be a non-empty string")
    return (True, "")


def validate_login(inputs, transport):
    inputs = inputs or {}
    for field in ("email", "password"):
        if not _non_empty_string(inputs.get(field)):
            return (False, f"{field} is required and must be a non-empty string")
    return (True, "")


def require_auth(inputs, transport):
    return (True, "")


def require_admin(inputs, transport):
    return (True, "")


def handle_cors_preflight(inputs, transport):
    inputs = inputs or {}
    origin = inputs.get("origin")
    if not origin:
        return (True, "")
    allowed = [o for o in [os.environ.get("FRONTEND_ORIGIN"), os.environ.get("CORS_ORIGIN"), "http://localhost:5173", "http://127.0.0.1:5173"] if o]
    if origin in allowed:
        return (True, "")
    return (False, "origin not allowed")


RULES = [{"fn": "handle_cors_preflight"}]

ROUTES = [
    {"path": "/api/auth/register", "method": "POST", "route_id": "register", "action": "register", "auth": "none", "rules": [{"fn": "validate_register"}, {"fn": "handle_cors_preflight"}]},
    {"path": "/api/auth/login", "method": "POST", "route_id": "login", "action": "login", "auth": "none", "rules": [{"fn": "validate_login"}, {"fn": "handle_cors_preflight"}]},
    {"path": "/api/me", "method": "GET", "route_id": "get_me", "action": "get_me", "auth": "bearer", "rules": [{"fn": "require_auth"}, {"fn": "handle_cors_preflight"}]},
    {"path": "/api/users", "method": "GET", "route_id": "list_users", "action": "list_users", "auth": "bearer-admin", "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "handle_cors_preflight"}]},
]
