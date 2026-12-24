"""Bridge for operations/users: GET /api/users (users_list).

Auth is bearer-token based and enforced in logic.py via
OUTBOUND_BRIDGES db/sessions.get_by_token_hash (with expiry check)
and db/users.get_by_id; admin role is required (403 otherwise)
and password_hash must never be returned.
"""


def require_auth(inputs, transport):
    """Pass-through: real bearer validation/expiry stays in logic.py."""
    return (True, "")


def admin_required(inputs, transport):
    """Pass-through: real admin check stays in logic.py."""
    return (True, "")


ROUTES = [
    {
        "path": "/api/users",
        "method": "GET",
        "route_id": "users_list",
        "action": "users_list",
        "auth": "bearer",
        "rules": [
            {"fn": "require_auth"},
            {"rule": "admin_required"},
            {"rule": "no_password_hash_in_response"},
        ],
    }
]

OUTBOUND_BRIDGES = [
    "db/sessions",
    "db/users",
]

RULES = [
    {"fn": "require_auth"},
    {"rule": "admin_required"},
    {"rule": "no_password_hash_in_response"},
]

# CORS: restricted to FRONTEND_ORIGIN env only (no wildcard).
# Real bearer validation/expiry/admin checks remain in logic.py;
# preflight/OPTIONS must not be rejected for missing auth here.
CORS_FRONTEND_ORIGIN_ENV = "FRONTEND_ORIGIN"
CORS_ALLOW_ANY_ORIGIN = False
CORS_WILDCARD_IF_UNSET = False
CORS_ALLOWED_HEADERS = ["Authorization", "Content-Type"]
CORS_ALLOWED_METHODS = ["GET", "OPTIONS"]


def cors_allowed_origin(inputs, transport):
    """Return the FRONTEND_ORIGIN env value only; never '*'."""
    import os
    return os.environ.get("FRONTEND_ORIGIN", "")


def handle_options(inputs, transport):
    """Pass-through for OPTIONS preflight without auth rejection."""
    return (True, "")


def cors_preflight(inputs, transport):
    """Pass-through for CORS preflight without auth rejection."""
    return (True, "")
