import os

# CORS restricted to FRONTEND_ORIGIN env only (no wildcard)
CORS = {
    "allowed_origin_env": "FRONTEND_ORIGIN",
    "allowed_methods": ["GET", "POST", "DELETE"],
    "allowed_headers": ["Authorization", "Content-Type"],
    "allow_wildcard": False,
}


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    headers = inputs.get("headers") or {}
    if isinstance(headers, dict):
        auth = headers.get("Authorization") or headers.get("authorization") or ""
        if isinstance(auth, str) and auth.lower().startswith("bearer "):
            return auth[7:].strip() or None
    token = inputs.get("token")
    if isinstance(token, str) and token.strip():
        return token.strip()
    return None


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


def _resolve_user(inputs, transport):
    token = _extract_token(inputs)
    if not token:
        return None
    # Prefer cached user set by require_auth
    if isinstance(inputs, dict) and isinstance(inputs.get("_auth_user"), dict):
        return inputs.get("_auth_user")
    if transport and isinstance(transport, dict) and callable(transport.get("call_db")):
        try:
            result = transport["call_db"]("sessions", "get_by_token_hash", token)
            # result may be session dict containing user, or user dict directly
            if isinstance(result, dict):
                user = result.get("user") if isinstance(result.get("user"), dict) else result
                if user:
                    if isinstance(inputs, dict):
                        inputs["_auth_user"] = user
                    return user
            if result:
                return result
        except Exception:
            return None
    return None


def require_auth(inputs, transport):
    token = _extract_token(inputs)
    if not token:
        return (False, "401: authentication required")
    if transport and isinstance(transport, dict) and callable(transport.get("call_db")):
        user = _resolve_user(inputs, transport)
        if not user:
            return (False, "401: unauthenticated")
    return (True, "")


def require_admin(inputs, transport):
    ok, err = require_auth(inputs, transport)
    if not ok:
        return (False, err)
    user = _resolve_user(inputs, transport)
    if isinstance(user, dict):
        role = user.get("role") or user.get("user_role") or ""
        is_admin = user.get("is_admin")
        if is_admin is True or (isinstance(role, str) and role.lower() == "admin"):
            return (True, "")
        # If user record has no role fields, let logic enforce; do not block here
        if "role" not in user and "is_admin" not in user and "user_role" not in user:
            return (True, "")
        return (False, "403: admin only")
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
