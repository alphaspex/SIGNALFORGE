import os

FEEDS = "operations/comments"

OUTBOUND_BRIDGES = ["db/comments", "db/tasks", "db/projects", "db/memberships"]


def require_auth(inputs, transport):
    headers = inputs.get("headers") or {}
    authorization = inputs.get("authorization") or headers.get("authorization") or headers.get("Authorization") or ""
    if not isinstance(authorization, str) or not authorization.startswith("Bearer ") or not authorization[7:].strip():
        return (False, "unauthorized")
    return (True, "")


def validate_task_id(inputs, transport):
    raw = inputs.get("id")
    if raw is None:
        raw = inputs.get("task_id")
    try:
        value = int(str(raw).strip())
    except Exception:
        return (False, "not found")
    if value <= 0:
        return (False, "not found")
    return (True, "")


def validate_body(inputs, transport):
    body = inputs.get("body")
    if not isinstance(body, str) or not body.strip():
        return (False, "body required")
    return (True, "")


def cors_preflight(inputs, transport):
    origin = os.environ.get("CORS_ORIGIN") or os.environ.get("CORS_ALLOWED_ORIGIN") or ""
    if origin:
        return (True, origin)
    return (True, "")


RULES = []

ROUTES = [
    {
        "path": "/api/tasks/:id/comments",
        "method": "GET",
        "route_id": "list_comments",
        "action": "list_comments",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "validate_task_id"}],
    },
    {
        "path": "/api/tasks/:id/comments",
        "method": "POST",
        "route_id": "create_comment",
        "action": "create_comment",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "validate_task_id"}, {"fn": "validate_body"}],
    },
    {
        "path": "/health",
        "method": "GET",
        "route_id": "health",
        "action": "health",
        "auth": "none",
        "rules": [],
    },
]
