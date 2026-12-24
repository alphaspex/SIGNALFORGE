ALLOWED_CALLERS = ["operations/projects", "operations/tasks", "operations/comments", "operations/auth"]

ROUTES = [
    {"route_id": "add_membership", "path": "/add_membership", "action": "add_membership", "handler": "add_membership", "function": "add_membership"},
    {"route_id": "remove_membership", "path": "/remove_membership", "action": "remove_membership", "handler": "remove_membership", "function": "remove_membership"},
    {"route_id": "is_member", "path": "/is_member", "action": "is_member", "handler": "is_member", "function": "is_member"},
    {"route_id": "list_project_ids_for_user", "path": "/list_project_ids_for_user", "action": "list_project_ids_for_user", "handler": "list_project_ids_for_user", "function": "list_project_ids_for_user"},
    {"route_id": "list_user_ids_for_project", "path": "/list_user_ids_for_project", "action": "list_user_ids_for_project", "handler": "list_user_ids_for_project", "function": "list_user_ids_for_project"},
    {"route_id": "list_members_for_project", "path": "/list_members_for_project", "action": "list_members_for_project", "handler": "list_members_for_project", "function": "list_members_for_project"},
]

RULES = [
    {"fn": "validate_caller"},
    {"action": "add_membership", "fn": "validate_both_ids"},
    {"action": "remove_membership", "fn": "validate_both_ids"},
    {"action": "is_member", "fn": "validate_both_ids"},
    {"action": "list_project_ids_for_user", "fn": "validate_user_id_only"},
    {"action": "list_user_ids_for_project", "fn": "validate_project_id_only"},
    {"action": "list_members_for_project", "fn": "validate_project_id_only"},
]


def _extract_caller(transport):
    if isinstance(transport, str):
        return transport
    if isinstance(transport, dict):
        for key in ("caller", "source", "from", "caller_service", "service", "origin"):
            value = transport.get(key)
            if isinstance(value, str) and value:
                return value
    return None


def _is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def validate_caller(inputs, transport):
    caller = _extract_caller(transport)
    if caller is not None and caller not in ALLOWED_CALLERS:
        return (False, "caller not allowed: %s" % caller)
    return (True, "")


def _validate_ids(inputs, required, allowed):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    extra = set(inputs.keys()) - set(allowed) - {"action"}
    if extra:
        return (False, "unknown fields: %s" % ",".join(sorted(str(k) for k in extra)))
    for field in required:
        if field not in inputs:
            return (False, "%s is required" % field)
        if not _is_positive_int(inputs.get(field)):
            return (False, "%s must be a positive integer" % field)
    return (True, "")


def validate_both_ids(inputs, transport):
    ok, err = validate_caller(inputs, transport)
    if not ok:
        return (ok, err)
    return _validate_ids(inputs, ["user_id", "project_id"], ["user_id", "project_id"])


def validate_user_id_only(inputs, transport):
    ok, err = validate_caller(inputs, transport)
    if not ok:
        return (ok, err)
    return _validate_ids(inputs, ["user_id"], ["user_id"])


def validate_project_id_only(inputs, transport):
    ok, err = validate_caller(inputs, transport)
    if not ok:
        return (ok, err)
    return _validate_ids(inputs, ["project_id"], ["project_id"])
