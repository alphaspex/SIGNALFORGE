ALLOWED_CALLERS = ["operations/tasks", "operations/comments", "operations/projects"]
ROUTES = []
FEEDS = "db/tasks"
OUTBOUND_BRIDGES = []

RULES = [
    {"action": "init_table", "fn": "validate_init_table"},
    {"action": "create_task", "fn": "validate_create_task"},
    {"action": "get_task_by_id", "fn": "validate_get_task_by_id"},
    {"action": "list_tasks_by_project", "fn": "validate_list_tasks_by_project"},
    {"action": "update_task", "fn": "validate_update_task"},
    {"action": "delete_task", "fn": "validate_delete_task"},
    {"action": "unassign_tasks_for_user", "fn": "validate_unassign_tasks_for_user"},
]

_STATUS_ENUM = ("todo", "doing", "done")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_unknown(inputs, allowed):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    unknown = [k for k in inputs.keys() if k not in allowed]
    if unknown:
        return (False, "unknown field(s): " + ", ".join(sorted(str(k) for k in unknown)))
    return (True, "")


def _check_required_int(inputs, field):
    if field not in inputs:
        return (False, field + " is required")
    if not _is_int(inputs[field]):
        return (False, field + " must be int")
    return (True, "")


def _check_optional_string(inputs, field):
    if field in inputs and not isinstance(inputs[field], str):
        return (False, field + " must be string")
    return (True, "")


def _check_optional_nullable_string(inputs, field):
    if field in inputs and inputs[field] is not None and not isinstance(inputs[field], str):
        return (False, field + " must be string or null")
    return (True, "")


def _check_optional_nullable_int(inputs, field):
    if field in inputs and inputs[field] is not None and not _is_int(inputs[field]):
        return (False, field + " must be int or null")
    return (True, "")


def _check_status(inputs):
    if "status" in inputs:
        if not isinstance(inputs["status"], str):
            return (False, "status must be string")
        if inputs["status"] not in _STATUS_ENUM:
            return (False, "status must be one of todo/doing/done")
    return (True, "")


def validate_init_table(inputs, transport):
    ok, err = _check_unknown(inputs, set())
    if not ok:
        return (False, err)
    return (True, "")


def validate_create_task(inputs, transport):
    ok, err = _check_unknown(inputs, {"project_id", "title", "description", "status", "assignee_id", "due_date"})
    if not ok:
        return (False, err)
    ok, err = _check_required_int(inputs, "project_id")
    if not ok:
        return (False, err)
    if "title" not in inputs:
        return (False, "title is required")
    if not isinstance(inputs["title"], str) or not inputs["title"].strip():
        return (False, "title must be non-empty string")
    for field, checker in (("description", _check_optional_string), ("due_date", _check_optional_nullable_string), ("assignee_id", _check_optional_nullable_int)):
        ok, err = checker(inputs, field)
        if not ok:
            return (False, err)
    ok, err = _check_status(inputs)
    if not ok:
        return (False, err)
    return (True, "")


def validate_get_task_by_id(inputs, transport):
    ok, err = _check_unknown(inputs, {"id"})
    if not ok:
        return (False, err)
    return _check_required_int(inputs, "id")


def validate_list_tasks_by_project(inputs, transport):
    ok, err = _check_unknown(inputs, {"project_id"})
    if not ok:
        return (False, err)
    return _check_required_int(inputs, "project_id")


def validate_update_task(inputs, transport):
    ok, err = _check_unknown(inputs, {"id", "title", "description", "status", "assignee_id", "due_date", "version"})
    if not ok:
        return (False, err)
    ok, err = _check_required_int(inputs, "id")
    if not ok:
        return (False, err)
    ok, err = _check_required_int(inputs, "version")
    if not ok:
        return (False, err)
    if "title" in inputs:
        if not isinstance(inputs["title"], str) or not inputs["title"].strip():
            return (False, "title must be non-empty string if present")
    for field, checker in (("description", _check_optional_string), ("due_date", _check_optional_nullable_string), ("assignee_id", _check_optional_nullable_int)):
        ok, err = checker(inputs, field)
        if not ok:
            return (False, err)
    ok, err = _check_status(inputs)
    if not ok:
        return (False, err)
    return (True, "")


def validate_delete_task(inputs, transport):
    ok, err = _check_unknown(inputs, {"id"})
    if not ok:
        return (False, err)
    return _check_required_int(inputs, "id")


def validate_unassign_tasks_for_user(inputs, transport):
    ok, err = _check_unknown(inputs, {"project_id", "assignee_id"})
    if not ok:
        return (False, err)
    ok, err = _check_required_int(inputs, "project_id")
    if not ok:
        return (False, err)
    return _check_required_int(inputs, "assignee_id")
