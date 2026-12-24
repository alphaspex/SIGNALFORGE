import os
import re

# TitanKron operations bridge for tasks capability.
# Defines incoming HTTP routes, outbound DB bridges, and validation/auth rules.
# CORS is restricted to FRONTEND_ORIGIN env only (no wildcard, wildcard_if_unset=false).
# Pass-through when no Origin header so request reaches logic (never 422/403 before logic).

FRONTEND_ORIGIN = os.environ.get("FRONTEND_ORIGIN", "")

OUTBOUND_BRIDGES = [
    "db/tasks",
    "db/projects",
    "db/memberships",
    "db/comments",
    "db/sessions",
    "db/users",
]

def _get_field(inputs, name):
    if not isinstance(inputs, dict):
        return None
    if name in inputs and inputs[name] is not None:
        return inputs[name]
    for container_key in ("params", "body", "query"):
        container = inputs.get(container_key)
        if isinstance(container, dict) and name in container:
            return container[name]
    return inputs.get(name)

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)

def _valid_date(v):
    if v is None:
        return True
    if not isinstance(v, str):
        return False
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return False
    try:
        y, m, d = [int(x) for x in v.split("-")]
        return 1 <= m <= 12 and 1 <= d <= 31
    except Exception:
        return False

def _extract_origin(inputs):
    if not isinstance(inputs, dict):
        return None
    containers = [inputs]
    for key in ("headers", "request", "meta", "data", "params", "body", "query"):
        v = inputs.get(key)
        if isinstance(v, dict):
            containers.append(v)
            for subkey in ("headers", "request", "meta", "data"):
                sv = v.get(subkey)
                if isinstance(sv, dict):
                    containers.append(sv)
    for container in containers:
        if not isinstance(container, dict):
            continue
        for k, val in container.items():
            if isinstance(k, str) and k.lower() == "origin" and val:
                return val
    return None

def require_auth(inputs, transport):
    return (True, "")

def require_member_or_admin(inputs, transport):
    return (True, "")

def validate_tasks_list(inputs, transport):
    return (True, "")

def validate_tasks_create(inputs, transport):
    return (True, "")

def validate_tasks_update(inputs, transport):
    return (True, "")

def validate_tasks_delete(inputs, transport):
    return (True, "")

def cors_restricted(inputs, transport):
    origin = _extract_origin(inputs)
    if not origin:
        return (True, "")
    allowed = os.environ.get("FRONTEND_ORIGIN", "") or FRONTEND_ORIGIN
    if allowed and allowed != "*" and origin == allowed:
        try:
            if isinstance(transport, dict):
                headers = transport.get("cors_headers")
                if isinstance(headers, dict):
                    headers["Access-Control-Allow-Origin"] = allowed
                    headers["Vary"] = "Origin"
                else:
                    transport["cors_headers"] = {"Access-Control-Allow-Origin": allowed, "Vary": "Origin"}
        except Exception:
            pass
        return (True, "")
    return (True, "")

RULES = [
    {"fn": "require_auth"},
    {"fn": "require_member_or_admin"},
    {"fn": "cors_restricted"},
    {"auth": "bearer", "description": "logic-side 401 via db/sessions.get_by_token_hash+db/users.get_by_id; bridge require_auth is pass-through, no Authorization required rule"},
    {"authorization": "logic-side 403 via db/memberships.is_member, 404 via db/projects.get_by_id/db/tasks.get_by_id; bridge require_member_or_admin is pass-through"},
    {"cors": "pass-through when no Origin, restricted to FRONTEND_ORIGIN only when Origin present and matches, no wildcard, wildcard_if_unset=false", "wildcard_if_unset": False},
]

ROUTES = [
    {
        "path": "/api/projects/:id/tasks",
        "method": "GET",
        "route_id": "tasks_list",
        "action": "tasks_list",
        "auth": "bearer",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "require_member_or_admin"},
            {"fn": "validate_tasks_list"},
            {"fn": "cors_restricted"},
            {"auth": "bearer", "description": "logic-side 401 via db/sessions.get_by_token_hash+db/users.get_by_id"},
            {"authorization": "logic-side 403 via db/memberships.is_member, 404 via db/projects.get_by_id/db/tasks.get_by_id"},
            {"logic_validation": "after auth logic-side: status todo|doing|done, assignee_id int, page>=1, limit default 20 max 100, search/q/title string; bridge validator is pass-through"},
        ],
    },
    {
        "path": "/api/projects/:id/tasks",
        "method": "POST",
        "route_id": "tasks_create",
        "action": "tasks_create",
        "auth": "bearer",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "require_member_or_admin"},
            {"fn": "validate_tasks_create"},
            {"fn": "cors_restricted"},
            {"auth": "bearer", "description": "logic-side 401 via db/sessions.get_by_token_hash+db/users.get_by_id"},
            {"authorization": "logic-side 403 via db/memberships.is_member, 404 via db/projects.get_by_id/db/tasks.get_by_id"},
            {"logic_validation": "after auth logic-side: title required non-empty, status enum default todo, due_date YYYY-MM-DD or null, assignee_id int-or-null; bridge validator is pass-through"},
        ],
    },
    {
        "path": "/api/tasks/:id",
        "method": "PATCH",
        "route_id": "tasks_update",
        "action": "tasks_update",
        "auth": "bearer",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "require_member_or_admin"},
            {"fn": "validate_tasks_update"},
            {"fn": "cors_restricted"},
            {"auth": "bearer", "description": "logic-side 401 via db/sessions.get_by_token_hash+db/users.get_by_id"},
            {"authorization": "logic-side 403 via db/memberships.is_member, 404 via db/projects.get_by_id/db/tasks.get_by_id"},
            {"logic_validation": "after auth logic-side: version required int, status enum, title non-empty if present, due_date YYYY-MM-DD or null, assignee_id int-or-null; bridge validator is pass-through"},
        ],
    },
    {
        "path": "/api/tasks/:id",
        "method": "DELETE",
        "route_id": "tasks_delete",
        "action": "tasks_delete",
        "auth": "bearer",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "require_member_or_admin"},
            {"fn": "validate_tasks_delete"},
            {"fn": "cors_restricted"},
            {"auth": "bearer", "description": "logic-side 401 via db/sessions.get_by_token_hash+db/users.get_by_id"},
            {"authorization": "logic-side 403 via db/memberships.is_member, 404 via db/tasks.get_by_id"},
            {"logic_validation": "after auth logic-side: id positive int; bridge validator is pass-through"},
        ],
    },
]
