import os

FEEDS = "operations/comments"

OUTBOUND_BRIDGES = ["db/comments", "db/tasks", "db/projects", "db/memberships"]


def require_auth(inputs, transport):
    return (True, "")


def validate_task_id(inputs, transport):
    return (True, "")


def validate_body(inputs, transport):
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
