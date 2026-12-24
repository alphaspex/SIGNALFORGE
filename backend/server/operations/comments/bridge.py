import os

FEEDS = "operations/comments"

OUTBOUND_BRIDGES = ["db/comments", "db/tasks", "db/projects", "db/memberships"]


def _has_bearer_token(inputs):
    if not isinstance(inputs, dict):
        return False
    candidates = []
    for key in ("authorization", "Authorization", "token", "access_token"):
        if key in inputs:
            candidates.append(inputs.get(key))
    headers = inputs.get("headers") or {}
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == "authorization":
                candidates.append(v)
    for authorization in candidates:
        if not isinstance(authorization, str):
            continue
        stripped = authorization.strip()
        if stripped.lower().startswith("bearer ") and bool(stripped[7:].strip()):
            return True
    return False


def _has_valid_shaped_bearer_token(inputs):
    # Valid-shaped = bearer token present AND token has exactly 2 dot parts.
    # Malformed (not exactly 2 parts) defers to logic 401.
    if not isinstance(inputs, dict):
        return False
    candidates = []
    for key in ("authorization", "Authorization", "token", "access_token"):
        if key in inputs:
            candidates.append(inputs.get(key))
    headers = inputs.get("headers") or {}
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == "authorization":
                candidates.append(v)
    for authorization in candidates:
        if not isinstance(authorization, str):
            continue
        stripped = authorization.strip()
        if stripped.lower().startswith("bearer "):
            token = stripped[7:].strip()
            if token and len(token.split(".")) == 2 and all(part.strip() for part in token.split(".")):
                return True
    return False


def require_auth(inputs, transport):
    # Non-rejecting pass-through at bridge-validation layer: absent/empty/
    # malformed/invalid/expired Authorization must reach logic, which
    # returns structured 401 {error: 'unauthorized'}. Never return
    # (False, 'unauthorized') here (that becomes 422 bridge_validation_rejected).
    return (True, "")


def validate_task_id(inputs, transport):
    # Defer to logic 401 priority when no/invalid Bearer (no bearer token
    # or malformed bearer token not exactly 2 dot parts).
    if not _has_valid_shaped_bearer_token(inputs):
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
    # Defer to logic 401 priority when no/invalid Bearer (no bearer token
    # or malformed bearer token not exactly 2 dot parts).
    if not _has_valid_shaped_bearer_token(inputs):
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
