import os

FEEDS = "operations/comments"

OUTBOUND_BRIDGES = ["db/comments", "db/tasks", "db/projects", "db/memberships"]


def _has_bearer_token(inputs):
    headers = inputs.get("headers") or {}
    if not isinstance(headers, dict):
        headers = {}
    authorization = inputs.get("authorization") or headers.get("authorization") or headers.get("Authorization") or ""
    if not isinstance(authorization, str):
        return False
    stripped = authorization.strip()
    return stripped.lower().startswith("bearer ") and bool(stripped[7:].strip())


def require_auth(inputs, transport):
    # Non-rejecting pass-through at bridge-validation layer: absent/empty/
    # malformed/invalid/expired Authorization must reach logic, which
    # returns structured 401 {error: 'unauthorized'}. Never return
    # (False, 'unauthorized') here (that becomes 422 bridge_validation_rejected).
    return (True, "")


def validate_task_id(inputs, transport):
    # Defer to logic 401 priority when no Bearer token is present.
    if not _has_bearer_token(inputs):
        return (True, "")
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
    # Defer to logic 401 priority when no Bearer token is present.
    if not _has_bearer_token(inputs):
        return (True, "")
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
