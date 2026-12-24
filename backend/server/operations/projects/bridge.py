import os

# CORS restricted to FRONTEND_ORIGIN env only (no wildcard)
CORS = {
    "allowed_origin_env": "FRONTEND_ORIGIN",
    "allowed_methods": ["GET", "POST", "DELETE"],
    "allowed_headers": ["Authorization", "Content-Type"],
    "allow_wildcard": False,
}


# Token extraction removed: bridge must not block missing tokens; logic.py handles auth.


def _get_body(inputs):
    if isinstance(inputs, dict):
        body = inputs.get("body")
        if isinstance(body, dict):
            return body
    return {}


def _get_params(inputs):
    if isinstance(inputs, dict):
        params = inputs.get("params")
        if isinstance(params, dict):
            return params
    return {}


def _get_query(inputs):
    if isinstance(inputs, dict):
        query = inputs.get("query")
        if isinstance(query, dict):
            return query
    return {}


# Auth resolution removed: bridge is pass-through; logic.py handles auth and returns 401 {error} on missing/invalid token.


def require_auth(inputs, transport):
    return (True, "")


def require_admin(inputs, transport):
    return (True, "")


def validate_project_id(inputs, transport):
    params = _get_params(inputs)
    raw = params.get("id")
    if raw is None and isinstance(inputs, dict):
        raw = inputs.get("id")
    try:
        val = int(raw)
    except Exception:
        return (False, "400: id must be positive int")
    if val <= 0:
        return (False, "400: id must be positive int")
    return (True, "")


def validate_create_name(inputs, transport):
    body = _get_body(inputs)
    name = body.get("name")
    if name is None and isinstance(inputs, dict):
        name = inputs.get("name")
    if not isinstance(name, str) or not name.strip():
        return (False, "400: name must be non-empty string")
    return (True, "")


def validate_add_member(inputs, transport):
    ok, err = validate_project_id(inputs, transport)
    if not ok:
        return (False, err)
    body = _get_body(inputs)
    user_id = body.get("user_id", inputs.get("user_id") if isinstance(inputs, dict) else None)
    email = body.get("email", inputs.get("email") if isinstance(inputs, dict) else None)
    if user_id is not None:
        try:
            val = int(user_id)
        except Exception:
            return (False, "400: user_id must be positive int or email string")
        if val <= 0:
            return (False, "400: user_id must be positive int or email string")
        return (True, "")
    if isinstance(email, str) and email.strip() and "@" in email:
        return (True, "")
    return (False, "400: user_id positive int or email required")


def validate_remove_member(inputs, transport):
    ok, err = validate_project_id(inputs, transport)
    if not ok:
        return (False, err)
    body = _get_body(inputs)
    query = _get_query(inputs)
    user_id = body.get("user_id")
    if user_id is None:
        user_id = query.get("user_id")
    if user_id is None and isinstance(inputs, dict):
        user_id = inputs.get("user_id")
    try:
        val = int(user_id)
    except Exception:
        return (False, "400: user_id must be positive int")
    if val <= 0:
        return (False, "400: user_id must be positive int")
    return (True, "")


RULES = [
    {"fn": "require_auth"},
]

OUTBOUND_BRIDGES = [
    "db/projects",
    "db/memberships",
    "db/users",
    "db/sessions",
    "db/tasks",
]

ROUTES = [
    {
        "path": "/api/projects",
        "method": "GET",
        "route_id": "projects_list",
        "action": "projects_list",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}],
    },
    {
        "path": "/api/projects",
        "method": "POST",
        "route_id": "projects_create",
        "action": "projects_create",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_create_name"}],
    },
    {
        "path": "/api/projects/:id/members",
        "method": "POST",
        "route_id": "projects_add_member",
        "action": "projects_add_member",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_add_member"}],
    },
    {
        "path": "/api/projects/:id/members",
        "method": "DELETE",
        "route_id": "projects_remove_member",
        "action": "projects_remove_member",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_remove_member"}],
    },
]
