ALLOWED_CALLERS = ["operations/projects", "operations/tasks", "operations/comments"]
ROUTES = []
OUTBOUND_BRIDGES = []

RULES = [
    {"action": "init_table", "fn": "validate_init_table"},
    {"action": "add_membership", "fn": "validate_add_membership"},
    {"action": "remove_membership", "fn": "validate_remove_membership"},
    {"action": "get_membership", "fn": "validate_get_membership"},
    {"action": "list_project_ids_for_user", "fn": "validate_list_project_ids_for_user"},
    {"action": "list_user_ids_for_project", "fn": "validate_list_user_ids_for_project"},
    {"action": "list_memberships_for_project", "fn": "validate_list_memberships_for_project"},
]


def _check_positive_int(inputs, field):
    if not isinstance(inputs, dict) or field not in inputs:
        return (False, f"missing required field: {field}")
    value = inputs[field]
    if isinstance(value, bool) or not isinstance(value, int):
        return (False, f"field {field} must be int")
    if value <= 0:
        return (False, f"field {field} must be positive")
    return (True, "")


def _check_fields(inputs, fields):
    for field in fields:
        ok, err = _check_positive_int(inputs, field)
        if not ok:
            return (False, err)
    return (True, "")


def validate_init_table(inputs, transport):
    return (True, "")


def validate_add_membership(inputs, transport):
    return _check_fields(inputs, ["user_id", "project_id"])


def validate_remove_membership(inputs, transport):
    return _check_fields(inputs, ["user_id", "project_id"])


def validate_get_membership(inputs, transport):
    return _check_fields(inputs, ["user_id", "project_id"])


def validate_list_project_ids_for_user(inputs, transport):
    return _check_fields(inputs, ["user_id"])


def validate_list_user_ids_for_project(inputs, transport):
    return _check_fields(inputs, ["project_id"])


def validate_list_memberships_for_project(inputs, transport):
    return _check_fields(inputs, ["project_id"])
