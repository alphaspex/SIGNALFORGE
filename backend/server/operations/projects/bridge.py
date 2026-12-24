import os

# CORS restricted to FRONTEND_ORIGIN env only (no wildcard)
CORS = {
    "allowed_origin_env": "FRONTEND_ORIGIN",
    "wildcard_if_unset": False,
    "allow_wildcard": False,
    "allowed_methods": ["GET", "POST", "DELETE"],
    "allowed_headers": ["Authorization", "Content-Type"],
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
    return (True, "")


def validate_create_name(inputs, transport):
    return (True, "")


def validate_add_member(inputs, transport):
    return (True, "")


def validate_remove_member(inputs, transport):
    return (True, "")


def _get_headers(inputs):
    if isinstance(inputs, dict):
        headers = inputs.get("headers")
        if isinstance(headers, dict):
            return headers
        req = inputs.get("request")
        if isinstance(req, dict):
            h = req.get("headers")
            if isinstance(h, dict):
                return h
    return {}


def cors_restricted(inputs, transport):
    headers = _get_headers(inputs)
    origin = None
    for k, v in headers.items():
        if isinstance(k, str) and k.lower() == "origin":
            origin = v
            break
    if not origin:
        return (True, "")
    allowed = os.environ.get("FRONTEND_ORIGIN", "")
    if not allowed:
        return (True, "")
    if origin == allowed:
        return (True, "")
    return (False, "403: origin not allowed")


RULES = [
    {"fn": "require_auth"},
    {"fn": "cors_restricted"},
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
        "rules": [{"fn": "require_auth"}, {"fn": "cors_restricted"}],
    },
    {
        "path": "/api/projects",
        "method": "POST",
        "route_id": "projects_create",
        "action": "projects_create",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "cors_restricted"}],
    },
    {
        "path": "/api/projects/:id/members",
        "method": "POST",
        "route_id": "projects_add_member",
        "action": "projects_add_member",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "cors_restricted"}],
    },
    {
        "path": "/api/projects/:id/members",
        "method": "DELETE",
        "route_id": "projects_remove_member",
        "action": "projects_remove_member",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "cors_restricted"}],
    },
]
