import os
import importlib.util

_logic_spec = importlib.util.spec_from_file_location("db_tasks_logic", os.path.join(os.path.dirname(os.path.abspath(__file__)), "logic.py"))
_logic = importlib.util.module_from_spec(_logic_spec)
_logic_spec.loader.exec_module(_logic)
handle = _logic.handle

__all__ = [
    "ALLOWED_CALLERS",
    "OUTBOUND_BRIDGES",
    "ROUTES",
    "RULES",
    "handle",
]

ALLOWED_CALLERS = [
    "operations/artifact_create_ops",
    "operations/dashboard_ops",
    "operations/export_ops",
    "operations/import_ops",
    "operations/reset_ops",
    "operations/run_event_create_ops",
    "operations/search_ops",
    "operations/task_create_ops",
    "operations/task_delete_ops",
    "operations/task_detail_ops",
    "operations/task_list_ops",
]

FEEDS = "db/tasks"

OUTBOUND_BRIDGES = []

ROUTES = []

RULES = [
    {"name": "tags_stored_as_json_string", "fn": "validate_tags_stored_as_json_string"},
    {"name": "ops_enforces_limits_and_enums", "fn": "validate_ops_enforces_limits_and_enums"},
    {"name": "create_task_required_types", "action": "create_task", "fn": "validate_create_task"},
    {"name": "get_task_required_types", "action": "get_task", "fn": "validate_get_task"},
    {"name": "update_task_required_types", "action": "update_task", "fn": "validate_update_task"},
    {"name": "delete_task_required_types", "action": "delete_task", "fn": "validate_delete_task"},
    {"name": "list_tasks_types", "action": "list_tasks", "fn": "validate_list_tasks"},
    {"name": "search_tasks_required_types", "action": "search_tasks", "fn": "validate_search_tasks"},
    {"name": "insert_with_id_required_types", "action": "insert_with_id", "fn": "validate_insert_with_id"},
    {"name": "metrics_for_dashboard_required_types", "action": "metrics_for_dashboard", "fn": "validate_metrics_for_dashboard"},
]


def _payload(inputs):
    if isinstance(inputs, dict):
        nested = inputs.get("inputs")
        if isinstance(nested, dict):
            return nested
        return inputs
    return {}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_required_str(payload, field, allow_empty=False):
    if field not in payload:
        return False, f"{field} is required"
    value = payload[field]
    if not isinstance(value, str):
        return False, f"{field} must be str"
    if not allow_empty and value == "":
        return False, f"{field} must be non-empty"
    return True, ""


def _check_optional_str(payload, field):
    if field in payload and payload[field] is not None and not isinstance(payload[field], str):
        return False, f"{field} must be str"
    return True, ""


def _check_optional_str_or_none(payload, field):
    if field in payload and payload[field] is not None and not isinstance(payload[field], str):
        return False, f"{field} must be str or None"
    return True, ""


def _check_required_int(payload, field):
    if field not in payload:
        return False, f"{field} is required"
    if not _is_int(payload[field]):
        return False, f"{field} must be int"
    return True, ""


def _check_optional_int(payload, field):
    if field in payload and payload[field] is not None and not _is_int(payload[field]):
        return False, f"{field} must be int"
    return True, ""


def _run_checks(payload, checks):
    for check in checks:
        ok, message = check(payload)
        if not ok:
            return False, message
    return True, ""


def validate_tags_stored_as_json_string(inputs, transport):
    payload = _payload(inputs)
    for field in ("tags_json", "tags"):
        if field in payload and payload[field] is not None and not isinstance(payload[field], str):
            return False, f"{field} must be str"
    return True, ""


def validate_ops_enforces_limits_and_enums(inputs, transport):
    return True, ""


def validate_create_task(inputs, transport):
    payload = _payload(inputs)
    checks = [
        lambda p: _check_required_str(p, "title"),
        lambda p: _check_required_str(p, "created_at", allow_empty=True),
        lambda p: _check_optional_str(p, "description"),
        lambda p: _check_optional_str(p, "status"),
        lambda p: _check_optional_str(p, "priority"),
        lambda p: _check_optional_str(p, "tags_json"),
        lambda p: _check_optional_str_or_none(p, "due_at"),
        lambda p: _check_optional_str(p, "updated_at"),
    ]
    ok, message = _run_checks(payload, checks)
    if not ok:
        return False, message
    # title must be non-empty (whitespace-only treated as empty)
    if isinstance(payload.get("title"), str) and payload["title"].strip() == "":
        return False, "title must be non-empty"
    status = payload.get("status")
    if status is not None and status != "" and status not in ("backlog", "queued", "in_progress", "blocked", "done", "cancelled"):
        return False, "status is invalid"
    priority = payload.get("priority")
    if priority is not None and priority != "" and priority not in ("low", "medium", "high", "urgent"):
        return False, "priority is invalid"
    return True, ""


def validate_get_task(inputs, transport):
    payload = _payload(inputs)
    return _run_checks(payload, [lambda p: _check_required_int(p, "id")])


def validate_update_task(inputs, transport):
    payload = _payload(inputs)
    checks = [
        lambda p: _check_required_int(p, "id"),
        lambda p: _check_required_str(p, "updated_at", allow_empty=True),
        lambda p: _check_optional_str(p, "title"),
        lambda p: _check_optional_str(p, "description"),
        lambda p: _check_optional_str(p, "status"),
        lambda p: _check_optional_str(p, "priority"),
        lambda p: _check_optional_str(p, "tags_json"),
        lambda p: _check_optional_str_or_none(p, "due_at"),
    ]
    return _run_checks(payload, checks)


def validate_delete_task(inputs, transport):
    payload = _payload(inputs)
    return _run_checks(payload, [lambda p: _check_required_int(p, "id")])


def validate_list_tasks(inputs, transport):
    payload = _payload(inputs)
    checks = [
        lambda p: _check_optional_str(p, "q"),
        lambda p: _check_optional_str(p, "status"),
        lambda p: _check_optional_str(p, "priority"),
        lambda p: _check_optional_str(p, "tag_json_substr"),
        lambda p: _check_optional_str(p, "due_state"),
        lambda p: _check_optional_str(p, "sort"),
        lambda p: _check_optional_int(p, "page"),
        lambda p: _check_optional_int(p, "page_size"),
    ]
    return _run_checks(payload, checks)


def validate_search_tasks(inputs, transport):
    payload = _payload(inputs)
    checks = [
        lambda p: _check_required_str(p, "q", allow_empty=True),
        lambda p: _check_optional_int(p, "limit"),
    ]
    return _run_checks(payload, checks)


def validate_insert_with_id(inputs, transport):
    payload = _payload(inputs)
    checks = [
        lambda p: _check_required_int(p, "id"),
        lambda p: _check_required_str(p, "title", allow_empty=True),
        lambda p: _check_required_str(p, "created_at", allow_empty=True),
        lambda p: _check_required_str(p, "updated_at", allow_empty=True),
        lambda p: _check_optional_str(p, "description"),
        lambda p: _check_optional_str(p, "status"),
        lambda p: _check_optional_str(p, "priority"),
        lambda p: _check_optional_str(p, "tags_json"),
        lambda p: _check_optional_str_or_none(p, "due_at"),
    ]
    return _run_checks(payload, checks)


def validate_metrics_for_dashboard(inputs, transport):
    payload = _payload(inputs)
    checks = [
        lambda p: _check_required_str(p, "now_iso", allow_empty=True),
        lambda p: _check_required_str(p, "start_of_day_iso", allow_empty=True),
    ]
    return _run_checks(payload, checks)
