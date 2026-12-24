import os
import re

# TitanKron operations bridge for tasks capability.
# Defines incoming HTTP routes, outbound DB bridges, and validation/auth rules.
# CORS is restricted to FRONTEND_ORIGIN env only (no wildcard).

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

def require_auth(inputs, transport):
    # Pass-through to logic: do not block, do not do raw-token db/sessions lookup in bridge.
    # Logic _auth will return 401 {error} via db/sessions.get_by_token_hash + db/users.get_by_id.
    return (True, "")

def require_member_or_admin(inputs, transport):
    # Pass-through / non-blocking: logic's 403/404 handling is authoritative and not pre-empted.
    return (True, "")

def validate_tasks_list(inputs, transport):
    status = _get_field(inputs, "status")
    if status is not None and status not in ("todo", "doing", "done"):
        return (False, "400 invalid status: must be todo|doing|done")
    assignee_id = _get_field(inputs, "assignee_id")
    if assignee_id is not None and not _is_int(assignee_id):
        try:
            assignee_id = int(assignee_id)
        except Exception:
            return (False, "400 assignee_id must be int")
    page = _get_field(inputs, "page")
    if page is not None:
        try:
            page = int(page)
        except Exception:
            return (False, "400 page must be int >=1")
        if page < 1:
            return (False, "400 page must be >=1")
    limit = _get_field(inputs, "limit")
    if limit is not None:
        try:
            limit = int(limit)
        except Exception:
            return (False, "400 limit must be int")
        if limit < 1:
            return (False, "400 limit must be >=1")
        if limit > 100:
            limit = 100
    for field in ("search", "q", "title"):
        v = _get_field(inputs, field)
        if v is not None and not isinstance(v, str):
            return (False, "400 %s must be string" % field)
    return (True, "")

def validate_tasks_create(inputs, transport):
    title = _get_field(inputs, "title")
    if title is None or not isinstance(title, str) or not title.strip():
        return (False, "400 title required non-empty")
    status = _get_field(inputs, "status")
    if status is not None and status not in ("todo", "doing", "done"):
        return (False, "400 invalid status: must be todo|doing|done")
    due_date = _get_field(inputs, "due_date")
    if due_date is not None and not _valid_date(due_date):
        return (False, "400 due_date must be YYYY-MM-DD or null")
    assignee_id = _get_field(inputs, "assignee_id")
    if assignee_id is not None and not _is_int(assignee_id):
        return (False, "400 assignee_id must be int or null")
    return (True, "")

def validate_tasks_update(inputs, transport):
    version = _get_field(inputs, "version")
    if version is None:
        version = _get_field(inputs, "expected_version")
    if version is None or not _is_int(version):
        return (False, "400 version required int")
    status = _get_field(inputs, "status")
    if status is not None and status not in ("todo", "doing", "done"):
        return (False, "400 invalid status: must be todo|doing|done")
    title = _get_field(inputs, "title")
    if title is not None and (not isinstance(title, str) or not title.strip()):
        return (False, "400 title must be non-empty if present")
    due_date = _get_field(inputs, "due_date")
    if due_date is not None and not _valid_date(due_date):
        return (False, "400 due_date must be YYYY-MM-DD or null")
    assignee_id = _get_field(inputs, "assignee_id")
    if assignee_id is not None and not _is_int(assignee_id):
        return (False, "400 assignee_id must be int or null")
    return (True, "")

def validate_tasks_delete(inputs, transport):
    tid = _get_field(inputs, "id")
    if tid is None:
        tid = _get_field(inputs, "task_id")
    if tid is None or not _is_int(tid) or tid <= 0:
        return (False, "400 id must be positive int")
    return (True, "")

def cors_restricted(inputs, transport):
    origin = FRONTEND_ORIGIN
    if not origin or origin == "*":
        return (False, "403 CORS origin not configured")
    return (True, "")

RULES = [
    {"fn": "require_auth"},
    {"fn": "require_member_or_admin"},
    {"fn": "cors_restricted"},
    {"auth": "bearer", "description": "logic-side db/sessions.get_by_token_hash + db/users.get_by_id; logic _auth returns 401 {error} if missing/invalid/expired (bridge require_auth is pass-through, no Authorization required field rule)"},
    {"authorization": "admin-or-member via logic db/memberships.is_member else 403, 404 for missing project/task (bridge require_member_or_admin is pass-through)"},
    {"cors": "restricted to FRONTEND_ORIGIN env only (no wildcard)"},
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
            {"auth": "bearer", "description": "logic-side db/sessions.get_by_token_hash + db/users.get_by_id; logic _auth returns 401"},
            {"status": "todo|doing|done else 400"},
            {"assignee_id": "int"},
            {"page": ">=1 default 1"},
            {"limit": "default 20 max 100"},
            {"search_q_title": "string"},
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
            {"auth": "bearer", "description": "logic-side db/sessions.get_by_token_hash + db/users.get_by_id; logic _auth returns 401"},
            {"title": "required non-empty"},
            {"status": "enum default todo"},
            {"due_date": "YYYY-MM-DD or null"},
            {"assignee_id": "int-or-null"},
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
            {"auth": "bearer", "description": "logic-side db/sessions.get_by_token_hash + db/users.get_by_id; logic _auth returns 401"},
            {"version": "required int else 400"},
            {"status": "enum"},
            {"title": "non-empty if present"},
            {"due_date": "YYYY-MM-DD or null"},
            {"assignee_id": "int-or-null"},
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
            {"auth": "bearer", "description": "logic-side db/sessions.get_by_token_hash + db/users.get_by_id; logic _auth returns 401"},
            {"id": "positive int"},
        ],
    },
]
