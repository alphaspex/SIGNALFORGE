"""Bridge for operations/comments.

Defines HTTP routes, outbound DB bridges, and validation/auth rules.
No raw SQL, no database drivers, no imports of other server modules.
CORS is restricted to FRONTEND_ORIGIN env only (no wildcard) and is
handled by the engine/frontend-origin configuration; this bridge
declares allowed headers Authorization/Content-Type and OPTIONS.
"""

import os

CORS_ORIGIN_ENV = "FRONTEND_ORIGIN"
CORS_ALLOWED_HEADERS = ["Authorization", "Content-Type"]
CORS_ALLOWED_METHODS = ["GET", "POST", "OPTIONS"]


def _extract_authorization(inputs):
    if not isinstance(inputs, dict):
        return None
    def _ci_get(d, names):
        if not isinstance(d, dict):
            return None
        lower = {str(k).lower(): v for k, v in d.items()}
        for n in names:
            v = lower.get(n.lower())
            if v:
                return v
        return None
    auth = _ci_get(inputs, ("authorization", "token", "access_token"))
    if auth:
        return auth
    for container_key in ("headers", "header", "request_headers"):
        auth = _ci_get(inputs.get(container_key), ("authorization", "token", "access_token"))
        if auth:
            return auth
    for container_key in ("params", "query", "inputs", "request", "context"):
        container = inputs.get(container_key)
        if isinstance(container, dict):
            auth = _ci_get(container, ("authorization", "token", "access_token"))
            if auth:
                return auth
            auth = _ci_get(container.get("headers"), ("authorization", "token", "access_token"))
            if auth:
                return auth
    return None


def _extract_param(inputs, name):
    if not isinstance(inputs, dict):
        return None
    for container_key in ("params", "path_params", "query", "inputs"):
        container = inputs.get(container_key)
        if isinstance(container, dict) and container.get(name) is not None:
            return container.get(name)
    if inputs.get(name) is not None:
        return inputs.get(name)
    return None


def _is_positive_int(value):
    try:
        if isinstance(value, bool):
            return False
        ivalue = int(value)
        # Reject floats with fractional part and non-numeric strings
        if isinstance(value, float) and value != ivalue:
            return False
        if isinstance(value, str) and value.strip() != str(ivalue) and value.strip() not in (str(ivalue),):
            # Allow leading +/zeros only if int conversion matches stripped numeric form
            stripped = value.strip().lstrip("+")
            if not stripped.isdigit():
                return False
        return ivalue > 0
    except Exception:
        return False


def require_auth(inputs, transport):
    # Pass-through: do NOT block here (no 422/401 from bridge).
    # logic.py _authenticate returns 401 {error} for missing/invalid/expired
    # via db/sessions.get_by_token_hash + db/users.get_by_id.
    _extract_authorization(inputs)
    return (True, "")


def validate_comments_list(inputs, transport):
    # Pass-through: do NOT block missing/invalid id/page/limit before logic.
    # logic.py returns 401 before 404/403/400 so anon/invalid-auth reaches logic.
    return (True, "")


def validate_comments_create(inputs, transport):
    # Pass-through: do NOT block missing/invalid id or body before logic.
    # logic.py returns 401 before 404/403/400 so anon/invalid-auth reaches logic.
    return (True, "")


def require_task_and_membership(inputs, transport):
    # Pass-through: logic.py enforces 401 via db/sessions.get_by_token_hash
    # + db/users.get_by_id, then 404 via db/tasks.get_by_id, then 403 via
    # db/memberships.is_member. No pre-logic blocking here.
    return (True, "")


def _extract_origin(inputs):
    if not isinstance(inputs, dict):
        return None
    def _ci_get(d, names):
        if not isinstance(d, dict):
            return None
        lower = {str(k).lower(): v for k, v in d.items()}
        for n in names:
            v = lower.get(n.lower())
            if v:
                return v
        return None
    origin = _ci_get(inputs, ("origin",))
    if origin:
        return origin
    for container_key in ("headers", "header", "request_headers"):
        origin = _ci_get(inputs.get(container_key), ("origin",))
        if origin:
            return origin
    for container_key in ("params", "query", "inputs", "request", "context"):
        container = inputs.get(container_key)
        if isinstance(container, dict):
            origin = _ci_get(container, ("origin",))
            if origin:
                return origin
            origin = _ci_get(container.get("headers"), ("origin",))
            if origin:
                return origin
    return None


def cors_restricted(inputs, transport):
    # Pass-through when no Origin header in any header container.
    # When Origin present, only allow FRONTEND_ORIGIN env value (never '*').
    # Return CORS headers only on exact env match.
    origin = _extract_origin(inputs)
    if not origin:
        return (True, "")
    allowed = None
    try:
        allowed = os.environ.get("FRONTEND_ORIGIN")
    except Exception:
        allowed = None
    if allowed and origin == allowed:
        headers = {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Headers": "Authorization, Content-Type",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        }
        return (True, headers)
    return (False, "403: CORS origin not allowed")


RULES = [
    {"fn": "cors_restricted"},
    {"fn": "require_auth"},
    {"fn": "require_task_and_membership"},
    {"rule": "bearer_auth_required_else_401", "via": "db/sessions.get_by_token_hash"},
    {"rule": "task_existence_else_404", "via": "db/tasks.get_by_id"},
    {"rule": "admin_or_project_member_else_403", "via": "db/memberships.is_member"},
    {"rule": "cors_restricted_to_frontend_origin_env", "env": "FRONTEND_ORIGIN", "wildcard": False, "allowed_headers": ["Authorization", "Content-Type"], "allowed_methods": ["GET", "POST", "OPTIONS"]},
]

ROUTES = [
    {
        "path": "/api/tasks/:id/comments",
        "method": "GET",
        "route_id": "comments_list",
        "action": "comments_list",
        "auth": "bearer",
        "rules": [
            {"fn": "cors_restricted"},
            {"fn": "require_auth"},
            {"fn": "validate_comments_list"},
            {"fn": "require_task_and_membership"},
            {"rule": "page_int_gte_1_default_1"},
            {"rule": "limit_int_1_to_100_default_20"},
        ],
    },
    {
        "path": "/api/tasks/:id/comments",
        "method": "POST",
        "route_id": "comments_create",
        "action": "comments_create",
        "auth": "bearer",
        "rules": [
            {"fn": "cors_restricted"},
            {"fn": "require_auth"},
            {"fn": "validate_comments_create"},
            {"fn": "require_task_and_membership"},
            {"rule": "body_required_non_empty_string_stripped_else_400"},
        ],
    },
]

OUTBOUND_BRIDGES = [
    "db/comments",
    "db/tasks",
    "db/memberships",
    "db/sessions",
    "db/users",
]
