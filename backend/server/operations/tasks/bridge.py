import os

FEEDS = "operations/tasks"
PORT = os.environ.get("PORT", "")
CORS_ORIGIN = os.environ.get("CORS_ORIGIN", "")

OUTBOUND_BRIDGES = ["db/tasks", "db/projects", "db/memberships", "db/users", "db/comments"]

STATUS_ENUM = ["todo", "doing", "done"]


def _get_authorization(inputs):
    if not isinstance(inputs, dict):
        return ""
    for key, value in inputs.items():
        if isinstance(key, str) and key.lower() == "authorization" and value:
            return str(value).strip()
    headers = None
    for key, value in inputs.items():
        if isinstance(key, str) and key.lower() == "headers" and isinstance(value, dict):
            headers = value
            break
    if isinstance(headers, dict):
        for key, value in headers.items():
            if isinstance(key, str) and key.lower() == "authorization" and value:
                return str(value).strip()
    for key, value in inputs.items():
        if isinstance(key, str) and key.lower() == "token" and value:
            token = str(value).strip()
            return token if token.lower().startswith("bearer ") else "Bearer " + token
    if isinstance(headers, dict):
        for key, value in headers.items():
            if isinstance(key, str) and key.lower() == "token" and value:
                token = str(value).strip()
                return token if token.lower().startswith("bearer ") else "Bearer " + token
    return ""


def _has_bearer_token(inputs):
    auth = _get_authorization(inputs)
    stripped = auth.strip() if isinstance(auth, str) else ""
    if not stripped or not stripped.lower().startswith("bearer ") or not stripped[7:].strip():
        return False
    return True


def require_auth(inputs, transport):
    # Authorization is OPTIONAL at bridge-validation layer: defer authoritative
    # bearer_hmac verification/expiry to logic.py, which returns structured
    # 401 {error: 'unauthorized'} instead of framework 422 bridge_validation_rejected.
    return (True, "")


def validate_path_id(inputs, transport):
    if not _has_bearer_token(inputs):
        return (True, "")
    if not isinstance(inputs, dict):
        return (False, "404 not found")
    raw = inputs.get("id") or inputs.get("project_id") or inputs.get("task_id") or ""
    # Path params may be nested under params/path_params
    if not raw:
        for container_key in ("params", "path_params", "path"):
            container = inputs.get(container_key)
            if isinstance(container, dict):
                raw = container.get("id") or container.get("project_id") or container.get("task_id") or ""
                if raw:
                    break
    try:
        value = int(str(raw).strip())
    except Exception:
        return (False, "404 not found")
    if value <= 0:
        return (False, "404 not found")
    return (True, "")


def validate_pagination(inputs, transport):
    if not _has_bearer_token(inputs):
        return (True, "")
    if not isinstance(inputs, dict):
        return (True, "")
    query = inputs.get("query") if isinstance(inputs.get("query"), dict) else {}
    page = query.get("page", inputs.get("page", 1))
    limit = query.get("limit", inputs.get("limit", 20))
    try:
        page_int = int(page)
        limit_int = int(limit)
    except Exception:
        return (False, "400 invalid pagination")
    if page_int < 1 or limit_int < 1:
        return (False, "400 invalid pagination")
    return (True, "")


def validate_create_task(inputs, transport):
    if not _has_bearer_token(inputs):
        return (True, "")
    body = inputs.get("body") if isinstance(inputs, dict) else None
    if not isinstance(body, dict):
        return (False, "400 title is required")
    title = body.get("title")
    if not isinstance(title, str) or not title.strip():
        return (False, "400 title must be non-empty")
    status = body.get("status")
    if status is not None and status not in STATUS_ENUM:
        return (False, "400 invalid status")
    return (True, "")


def validate_update_task(inputs, transport):
    if not _has_bearer_token(inputs):
        return (True, "")
    body = inputs.get("body") if isinstance(inputs, dict) else None
    if not isinstance(body, dict):
        return (False, "400 version is required")
    version = body.get("version")
    if version is None or isinstance(version, bool):
        return (False, "400 version is required")
    try:
        version_int = int(version)
    except Exception:
        return (False, "400 version must be int")
    if str(version).strip() != str(version_int) and not isinstance(version, int):
        try:
            int(str(version).strip())
        except Exception:
            return (False, "400 version must be int")
    if "title" in body:
        title = body.get("title")
        if not isinstance(title, str) or not title.strip():
            return (False, "400 title must be non-empty")
    status = body.get("status")
    if status is not None and status not in STATUS_ENUM:
        return (False, "400 invalid status")
    return (True, "")


RULES = [
    {"fn": "require_auth"},
    {"fn": "validate_path_id"},
    {"rule": "bearer_hmac_auth_required_all_routes_401_missing_invalid_expired"},
    {"rule": "path_id_string_int_coercion_gt_0_else_404"},
    {"rule": "membership_or_admin_check_enforced_in_logic_403"},
    {"rule": "status_enum_todo_doing_done"},
    {"rule": "title_non_empty"},
    {"rule": "version_required_int_on_update"},
    {"rule": "pagination_defaults_page_1_limit_20"},
    {"rule": "port_cors_env_only_no_hardcoded_secrets"},
]

ROUTES = [
    {
        "path": "/api/projects/:id/tasks",
        "method": "GET",
        "route_id": "list_tasks",
        "action": "list_tasks",
        "auth": "bearer_hmac",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "validate_path_id"},
            {"fn": "validate_pagination"},
            {"rule": "membership_or_admin_check_enforced_in_logic_403"},
            {"rule": "pagination_defaults_page_1_limit_20"},
        ],
    },
    {
        "path": "/api/projects/:id/tasks",
        "method": "POST",
        "route_id": "create_task",
        "action": "create_task",
        "auth": "bearer_hmac",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "validate_path_id"},
            {"fn": "validate_create_task"},
            {"rule": "membership_or_admin_check_enforced_in_logic_403"},
            {"rule": "status_enum_todo_doing_done"},
            {"rule": "title_non_empty"},
        ],
    },
    {
        "path": "/api/tasks/:id",
        "method": "PATCH",
        "route_id": "update_task",
        "action": "update_task",
        "auth": "bearer_hmac",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "validate_path_id"},
            {"fn": "validate_update_task"},
            {"rule": "membership_or_admin_check_enforced_in_logic_403"},
            {"rule": "status_enum_todo_doing_done"},
            {"rule": "title_non_empty"},
            {"rule": "version_required_int_on_update"},
        ],
    },
    {
        "path": "/api/tasks/:id",
        "method": "DELETE",
        "route_id": "delete_task",
        "action": "delete_task",
        "auth": "bearer_hmac",
        "rules": [
            {"fn": "require_auth"},
            {"fn": "validate_path_id"},
            {"rule": "membership_or_admin_check_enforced_in_logic_403"},
        ],
    },
]
