ALLOWED_CALLERS = ["operations/comments", "operations/tasks"]

ROUTES = [
    {"route_id": "create_comment", "path": "/create_comment", "action": "create_comment", "handler": "create_comment"},
    {"route_id": "list_by_task", "path": "/list_by_task", "action": "list_by_task", "handler": "list_by_task"},
    {"route_id": "get_by_id", "path": "/get_by_id", "action": "get_by_id", "handler": "get_by_id"},
    {"route_id": "delete_by_task", "path": "/delete_by_task", "action": "delete_by_task", "handler": "delete_by_task"},
    {"route_id": "delete_comment", "path": "/delete_comment", "action": "delete_comment", "handler": "delete_comment"},
]

RULES = [
    {"action": "create_comment", "field": "task_id", "type": "int", "min": 1, "not_empty": True},
    {"action": "create_comment", "field": "user_id", "type": "int", "min": 1, "not_empty": True},
    {"action": "create_comment", "field": "body", "type": "string", "not_empty": True, "strip": True},
    {"action": "create_comment", "fn": "validate_create_comment"},
    {"action": "list_by_task", "field": "task_id", "type": "int", "min": 1, "not_empty": True},
    {"action": "list_by_task", "field": "limit", "type": "int", "min": 1, "max": 200, "optional": True},
    {"action": "list_by_task", "field": "offset", "type": "int", "min": 0, "optional": True},
    {"action": "list_by_task", "fn": "validate_list_by_task"},
    {"action": "get_by_id", "field": "id", "type": "int", "min": 1, "not_empty": True},
    {"action": "get_by_id", "fn": "validate_get_by_id"},
    {"action": "delete_by_task", "field": "task_id", "type": "int", "min": 1, "not_empty": True},
    {"action": "delete_by_task", "fn": "validate_delete_by_task"},
    {"action": "delete_comment", "field": "id", "type": "int", "min": 1, "not_empty": True},
    {"action": "delete_comment", "fn": "validate_delete_comment"},
]


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _check_caller(transport):
    caller = None
    if isinstance(transport, dict):
        caller = transport.get("caller") or transport.get("source") or transport.get("service")
    elif isinstance(transport, str):
        caller = transport
    if caller is not None and caller not in ALLOWED_CALLERS:
        return False, "caller not allowed"
    return True, ""


def _check_unknown(inputs, allowed):
    extra = set(inputs.keys()) - set(allowed)
    if extra:
        return False, "unknown field: " + ",".join(sorted(extra))
    return True, ""


def validate_create_comment(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    if not isinstance(inputs, dict):
        return False, "inputs must be dict"
    ok, err = _check_unknown(inputs, {"task_id", "user_id", "body"})
    if not ok:
        return False, err
    if "task_id" not in inputs or not _is_int(inputs.get("task_id")) or inputs["task_id"] <= 0:
        return False, "task_id must be int > 0"
    if "user_id" not in inputs or not _is_int(inputs.get("user_id")) or inputs["user_id"] <= 0:
        return False, "user_id must be int > 0"
    body = inputs.get("body")
    if not isinstance(body, str) or not body.strip():
        return False, "body must be non-empty string"
    return True, ""


def validate_list_by_task(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    if not isinstance(inputs, dict):
        return False, "inputs must be dict"
    ok, err = _check_unknown(inputs, {"task_id", "limit", "offset"})
    if not ok:
        return False, err
    if "task_id" not in inputs or not _is_int(inputs.get("task_id")) or inputs["task_id"] <= 0:
        return False, "task_id must be int > 0"
    if "limit" in inputs and inputs["limit"] is not None:
        if not _is_int(inputs["limit"]) or not (1 <= inputs["limit"] <= 200):
            return False, "limit must be int 1-200"
    if "offset" in inputs and inputs["offset"] is not None:
        if not _is_int(inputs["offset"]) or inputs["offset"] < 0:
            return False, "offset must be int >= 0"
    return True, ""


def validate_get_by_id(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    if not isinstance(inputs, dict):
        return False, "inputs must be dict"
    ok, err = _check_unknown(inputs, {"id"})
    if not ok:
        return False, err
    if "id" not in inputs or not _is_int(inputs.get("id")) or inputs["id"] <= 0:
        return False, "id must be int > 0"
    return True, ""


def validate_delete_by_task(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    if not isinstance(inputs, dict):
        return False, "inputs must be dict"
    ok, err = _check_unknown(inputs, {"task_id"})
    if not ok:
        return False, err
    if "task_id" not in inputs or not _is_int(inputs.get("task_id")) or inputs["task_id"] <= 0:
        return False, "task_id must be int > 0"
    return True, ""


def validate_delete_comment(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    if not isinstance(inputs, dict):
        return False, "inputs must be dict"
    ok, err = _check_unknown(inputs, {"id"})
    if not ok:
        return False, err
    if "id" not in inputs or not _is_int(inputs.get("id")) or inputs["id"] <= 0:
        return False, "id must be int > 0"
    return True, ""
