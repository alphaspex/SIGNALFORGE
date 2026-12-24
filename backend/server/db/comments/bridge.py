"""Bridge for db/comments - validators only, no logic/SQL, no HTTP routes."""

ALLOWED_CALLERS = ["operations/comments", "operations/tasks"]
FEEDS = "db/comments"
OUTBOUND_BRIDGES = []
ROUTES = []

RULES = [
    {"action": "init_table", "fn": "validate_init_table"},
    {"action": "create_comment", "fn": "validate_create_comment"},
    {"action": "list_comments_by_task", "fn": "validate_list_comments_by_task"},
    {"action": "delete_comments_by_task", "fn": "validate_delete_comments_by_task"},
    {"action": "get_comment_by_id", "fn": "validate_get_comment_by_id"},
]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_caller(transport):
    if isinstance(transport, dict):
        caller = transport.get("caller") or transport.get("source") or transport.get("caller_service")
        if caller is not None and caller not in ALLOWED_CALLERS:
            return False, "caller not allowed: %s" % caller
    return True, ""


def _check_fields(inputs, required, optional):
    if not isinstance(inputs, dict):
        return False, "inputs must be a dict"
    allowed = set(required) | set(optional)
    unknown = set(inputs.keys()) - allowed
    if unknown:
        return False, "unknown field(s): %s" % ", ".join(sorted(unknown))
    for field in required:
        if field not in inputs:
            return False, "missing required field: %s" % field
    return True, ""


def validate_init_table(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    return _check_fields(inputs, [], [])


def validate_create_comment(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    ok, err = _check_fields(inputs, ["task_id", "user_id", "body"], ["created_at"])
    if not ok:
        return False, err
    if not _is_int(inputs.get("task_id")):
        return False, "task_id must be int"
    if not _is_int(inputs.get("user_id")):
        return False, "user_id must be int"
    body = inputs.get("body")
    if not isinstance(body, str):
        return False, "body must be string"
    if not body.strip():
        return False, "body must be non-empty"
    if "created_at" in inputs and inputs["created_at"] is not None and not isinstance(inputs["created_at"], str):
        return False, "created_at must be string"
    return True, ""


def validate_list_comments_by_task(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    ok, err = _check_fields(inputs, ["task_id"], [])
    if not ok:
        return False, err
    if not _is_int(inputs.get("task_id")):
        return False, "task_id must be int"
    return True, ""


def validate_delete_comments_by_task(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    ok, err = _check_fields(inputs, ["task_id"], [])
    if not ok:
        return False, err
    if not _is_int(inputs.get("task_id")):
        return False, "task_id must be int"
    return True, ""


def validate_get_comment_by_id(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return False, err
    ok, err = _check_fields(inputs, ["id"], [])
    if not ok:
        return False, err
    if not _is_int(inputs.get("id")):
        return False, "id must be int"
    return True, ""
