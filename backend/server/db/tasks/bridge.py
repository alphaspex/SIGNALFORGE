ALLOWED_CALLERS = ["operations/tasks", "operations/projects", "operations/comments"]

ROUTES = []

RULES = [
    {"action": "create_task", "field": "project_id", "type": "int", "required": True},
    {"action": "create_task", "field": "title", "type": "str", "required": True, "not_empty": True},
    {"action": "create_task", "field": "description", "type": "str", "required": False},
    {"action": "create_task", "field": "status", "type": "str", "required": False, "enum": ["todo", "doing", "done"]},
    {"action": "create_task", "field": "assignee_id", "type": "int-or-null", "required": False},
    {"action": "create_task", "field": "due_date", "type": "str-or-null", "required": False},
    {"action": "create_task", "fn": "validate_create_task"},
    {"action": "get_by_id", "field": "id", "type": "int", "required": True},
    {"action": "get_by_id", "fn": "validate_get_by_id"},
    {"action": "list_by_project", "field": "project_id", "type": "int", "required": True},
    {"action": "list_by_project", "field": "status", "type": "str", "required": False, "enum": ["todo", "doing", "done"]},
    {"action": "list_by_project", "field": "assignee_id", "type": "int-or-null", "required": False},
    {"action": "list_by_project", "field": "search", "type": "str", "required": False},
    {"action": "list_by_project", "field": "limit", "type": "int", "required": False, "min": 1},
    {"action": "list_by_project", "field": "offset", "type": "int", "required": False, "min": 0},
    {"action": "list_by_project", "fn": "validate_list_by_project"},
    {"action": "update_with_version", "field": "id", "type": "int", "required": True},
    {"action": "update_with_version", "field": "expected_version", "type": "int", "required": True, "min": 1},
    {"action": "update_with_version", "field": "assignee_id", "type": "int-or-null", "required": True},
    {"action": "update_with_version", "field": "title", "type": "str", "required": False, "not_empty": True},
    {"action": "update_with_version", "field": "description", "type": "str", "required": False},
    {"action": "update_with_version", "field": "status", "type": "str", "required": False, "enum": ["todo", "doing", "done"]},
    {"action": "update_with_version", "field": "due_date", "type": "str-or-null", "required": False},
    {"action": "update_with_version", "fn": "validate_update_with_version"},
    {"action": "delete_task", "field": "id", "type": "int", "required": True},
    {"action": "delete_task", "fn": "validate_delete_task"},
    {"action": "unassign_by_user_in_project", "field": "project_id", "type": "int", "required": True},
    {"action": "unassign_by_user_in_project", "field": "user_id", "type": "int", "required": True},
    {"action": "unassign_by_user_in_project", "fn": "validate_unassign_by_user_in_project"},
]

_STATUSES = ("todo", "doing", "done")


def _is_int(value):
    return type(value) is int


def _check_unknown(inputs, allowed):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    unknown = [k for k in inputs.keys() if k not in allowed]
    if unknown:
        return False, "unknown field(s): " + ", ".join(sorted(str(k) for k in unknown))
    return True, ""


def validate_create_task(inputs, transport):
    ok, err = _check_unknown(inputs, {"project_id", "title", "description", "status", "assignee_id", "due_date"})
    if not ok:
        return False, err
    if "project_id" not in inputs or not _is_int(inputs.get("project_id")):
        return False, "project_id is required and must be int"
    if "title" not in inputs or not isinstance(inputs.get("title"), str) or not inputs["title"].strip():
        return False, "title is required and must be non-empty str"
    if "description" in inputs and not isinstance(inputs["description"], str):
        return False, "description must be str if present"
    if "status" in inputs and inputs["status"] not in _STATUSES:
        return False, "status must be one of todo, doing, done"
    if "assignee_id" in inputs and inputs["assignee_id"] is not None and not _is_int(inputs["assignee_id"]):
        return False, "assignee_id must be int or null"
    if "due_date" in inputs and inputs["due_date"] is not None and not isinstance(inputs["due_date"], str):
        return False, "due_date must be str or null"
    return True, ""


def validate_get_by_id(inputs, transport):
    ok, err = _check_unknown(inputs, {"id"})
    if not ok:
        return False, err
    if "id" not in inputs or not _is_int(inputs.get("id")):
        return False, "id is required and must be int"
    return True, ""


def validate_list_by_project(inputs, transport):
    ok, err = _check_unknown(inputs, {"project_id", "status", "assignee_id", "search", "limit", "offset"})
    if not ok:
        return False, err
    if "project_id" not in inputs or not _is_int(inputs.get("project_id")):
        return False, "project_id is required and must be int"
    if "status" in inputs and inputs["status"] is not None and inputs["status"] not in _STATUSES:
        return False, "status must be one of todo, doing, done"
    if "assignee_id" in inputs and inputs["assignee_id"] is not None and not _is_int(inputs["assignee_id"]):
        return False, "assignee_id must be int or null"
    if "search" in inputs and inputs["search"] is not None and not isinstance(inputs["search"], str):
        return False, "search must be str"
    if "limit" in inputs and inputs["limit"] is not None and (not _is_int(inputs["limit"]) or inputs["limit"] < 1):
        return False, "limit must be int >= 1"
    if "offset" in inputs and inputs["offset"] is not None and (not _is_int(inputs["offset"]) or inputs["offset"] < 0):
        return False, "offset must be int >= 0"
    return True, ""


def validate_update_with_version(inputs, transport):
    ok, err = _check_unknown(inputs, {"id", "expected_version", "assignee_id", "title", "description", "status", "due_date"})
    if not ok:
        return False, err
    if "id" not in inputs or not _is_int(inputs.get("id")):
        return False, "id is required and must be int"
    if "expected_version" not in inputs or not _is_int(inputs.get("expected_version")) or inputs["expected_version"] < 1:
        return False, "expected_version is required and must be int >= 1"
    if "assignee_id" not in inputs:
        return False, "assignee_id is required (int or null)"
    if inputs["assignee_id"] is not None and not _is_int(inputs["assignee_id"]):
        return False, "assignee_id must be int or null"
    if "title" in inputs and (not isinstance(inputs["title"], str) or not inputs["title"].strip()):
        return False, "title must be non-empty str if present"
    if "description" in inputs and not isinstance(inputs["description"], str):
        return False, "description must be str if present"
    if "status" in inputs and inputs["status"] not in _STATUSES:
        return False, "status must be one of todo, doing, done"
    if "due_date" in inputs and inputs["due_date"] is not None and not isinstance(inputs["due_date"], str):
        return False, "due_date must be str or null"
    return True, ""


def validate_delete_task(inputs, transport):
    ok, err = _check_unknown(inputs, {"id"})
    if not ok:
        return False, err
    if "id" not in inputs or not _is_int(inputs.get("id")):
        return False, "id is required and must be int"
    return True, ""


def validate_unassign_by_user_in_project(inputs, transport):
    ok, err = _check_unknown(inputs, {"project_id", "user_id"})
    if not ok:
        return False, err
    if "project_id" not in inputs or not _is_int(inputs.get("project_id")):
        return False, "project_id is required and must be int"
    if "user_id" not in inputs or not _is_int(inputs.get("user_id")):
        return False, "user_id is required and must be int"
    return True, ""
