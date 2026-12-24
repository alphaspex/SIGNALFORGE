"""Bridge for operations/users: GET /api/users (users_list).

Auth is bearer-token based and enforced in logic.py via
OUTBOUND_BRIDGES db/sessions.get_by_token_hash (with expiry check)
and db/users.get_by_id; admin role is required (403 otherwise)
and password_hash must never be returned.
"""


def require_auth(inputs, transport):
    """Require a bearer token presence; full validation happens in logic."""
    if not isinstance(inputs, dict):
        return (False, "unauthorized")
    token = inputs.get("token")
    if token:
        return (True, "")
    headers = inputs.get("headers") or {}
    auth = ""
    if isinstance(headers, dict):
        auth = headers.get("Authorization") or headers.get("authorization") or ""
    auth = auth or inputs.get("Authorization") or inputs.get("authorization") or ""
    if isinstance(auth, str) and auth.strip():
        return (True, "")
    return (False, "unauthorized")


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
