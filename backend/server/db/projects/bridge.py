ALLOWED_CALLERS = ["operations/projects", "operations/tasks", "operations/comments", "operations/auth"]

ROUTES = [
    {"route_id": "create_project", "path": "/projects/create_project", "action": "create_project", "handler": "create_project"},
    {"route_id": "get_by_id", "path": "/projects/get_by_id", "action": "get_by_id", "handler": "get_by_id"},
    {"route_id": "list_all", "path": "/projects/list_all", "action": "list_all", "handler": "list_all"},
    {"route_id": "get_many_by_ids", "path": "/projects/get_many_by_ids", "action": "get_many_by_ids", "handler": "get_many_by_ids"},
    {"route_id": "delete_project", "path": "/projects/delete_project", "action": "delete_project", "handler": "delete_project"},
]

RULES = [
    {"action": "create_project", "field": "name", "not_empty": True},
    {"action": "create_project", "fn": "validate_create_project"},
    {"action": "get_by_id", "field": "id", "positive_int": True},
    {"action": "get_by_id", "fn": "validate_get_by_id"},
    {"action": "list_all", "fn": "validate_list_all"},
    {"action": "get_many_by_ids", "field": "ids", "list_of_positive_ints": True},
    {"action": "get_many_by_ids", "fn": "validate_get_many_by_ids"},
    {"action": "delete_project", "field": "id", "positive_int": True},
    {"action": "delete_project", "fn": "validate_delete_project"},
]


def _is_positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def validate_create_project(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "create_project requires inputs dict")
    name = inputs.get("name")
    if not isinstance(name, str) or not name.strip():
        return (False, "create_project requires name as non-empty trimmed string")
    return (True, "")


def validate_get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "get_by_id requires inputs dict")
    if not _is_positive_int(inputs.get("id")):
        return (False, "get_by_id requires id as positive integer")
    return (True, "")


def validate_list_all(inputs, transport):
    if inputs is None:
        return (True, "")
    if not isinstance(inputs, dict):
        return (False, "list_all requires inputs dict")
    return (True, "")


def validate_get_many_by_ids(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "get_many_by_ids requires inputs dict")
    ids = inputs.get("ids")
    if not isinstance(ids, list):
        return (False, "get_many_by_ids requires ids as list of positive integers")
    for item in ids:
        if not _is_positive_int(item):
            return (False, "get_many_by_ids requires ids as list of positive integers")
    return (True, "")


def validate_delete_project(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "delete_project requires inputs dict")
    if not _is_positive_int(inputs.get("id")):
        return (False, "delete_project requires id as positive integer")
    return (True, "")
