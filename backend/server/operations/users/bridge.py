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
