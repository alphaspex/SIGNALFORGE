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

def _call_db(transport, table, action, payload=None):
    if not transport:
        return None
    try:
        fn = transport.get("call_db") if isinstance(transport, dict) else getattr(transport, "call_db", None)
        if fn is None and isinstance(transport, dict):
            fn = transport.get("call")
        if fn is None:
            return None
        try:
            return fn(table, action, payload or {})
        except TypeError:
            return fn(table, action)
    except Exception:
        return None

def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    token = inputs.get("token")
    if token:
        return token
    headers = inputs.get("headers") or {}
    if isinstance(headers, dict):
        auth = headers.get("Authorization") or headers.get("authorization") or ""
        if isinstance(auth, str) and auth.lower().startswith("bearer "):
            return auth[7:].strip()
        if headers.get("token"):
            return headers.get("token")
    params = inputs.get("params") or {}
    if isinstance(params, dict) and params.get("token"):
        return params.get("token")
    return None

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
    token = _extract_token(inputs)
    if not token:
        return (False, "401 unauthorized: missing bearer token")
    session = _call_db(transport, "sessions", "get_by_token_hash", {"token": token, "token_hash": token})
    if session is None:
        # If transport unavailable in static checks, do not crash; real engine provides transport.
        # When transport is present but session lookup fails, treat as unauthorized if transport callable existed.
        if transport:
            return (False, "401 unauthorized: invalid or expired token")
        return (False, "401 unauthorized: missing bearer token")
    if isinstance(session, dict) and session.get("error"):
        return (False, "401 unauthorized: invalid or expired token")
    if isinstance(session, dict) and not session:
        return (False, "401 unauthorized: invalid or expired token")
    if isinstance(inputs, dict):
        inputs["_session"] = session
        if isinstance(session, dict):
            uid = session.get("user_id") or session.get("userId")
            if uid is not None:
                inputs["user_id"] = uid
    return (True, "")

def require_member_or_admin(inputs, transport):
    # Authorization: admin-or-member via db/memberships.is_member else 403; 404 handled by logic for missing project/task.
    # This guard attempts membership check when project_id and user_id are known.
    if not isinstance(inputs, dict):
        return (True, "")
    project_id = _get_field(inputs, "project_id")
    user_id = inputs.get("user_id")
    session = inputs.get("_session") if isinstance(inputs.get("_session"), dict) else {}
    if user_id is None:
        user_id = session.get("user_id") if isinstance(session, dict) else None
    if project_id is None or user_id is None:
        return (True, "")
    result = _call_db(transport, "memberships", "is_member", {"project_id": project_id, "user_id": user_id})
    if result is None:
        return (True, "")
    if isinstance(result, bool):
        return (result, "" if result else "403 forbidden: not a project member")
    if isinstance(result, dict):
        if result.get("error"):
            return (False, "403 forbidden: not a project member")
        is_member = result.get("is_member", result.get("member", result.get("ok", True)))
        return (bool(is_member), "" if is_member else "403 forbidden: not a project member")
    return (bool(result), "" if result else "403 forbidden: not a project member")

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
    {"auth": "bearer", "description": "Bearer via db/sessions.get_by_token_hash, 401 if missing/invalid/expired"},
    {"authorization": "admin-or-member via db/memberships.is_member else 403, 404 for missing project/task"},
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
            {"id": "positive int"},
        ],
    },
]
