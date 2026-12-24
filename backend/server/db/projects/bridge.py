ALLOWED_CALLERS = ["operations/projects", "operations/tasks", "operations/comments"]
ROUTES = []

RULES = [
    {"action": "create_project", "field": "name", "type": "string", "not_empty": True, "required": True},
    {"action": "create_project", "field": "created_at", "type": "string", "required": False},
    {"action": "get_project_by_id", "field": "id", "type": "int", "required": True},
    {"action": "init_table", "fn": "validate_init_table"},
    {"action": "create_project", "fn": "validate_create_project"},
    {"action": "get_project_by_id", "fn": "validate_get_project_by_id"},
    {"action": "list_projects", "fn": "validate_list_projects"},
    {"fn": "validate_known_action"},
]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_known_action(inputs, transport):
    action = inputs.get("action") if isinstance(inputs, dict) else None
    if action not in ("init_table", "create_project", "get_project_by_id", "list_projects"):
        return (False, "error: unknown action")
    return (True, "")


def validate_init_table(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "error: inputs must be an object")
    allowed = {"action"}
    unknown = set(inputs.keys()) - allowed
    if unknown:
        return (False, "error: unknown field(s): " + ", ".join(sorted(unknown)))
    return (True, "")


def validate_create_project(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "error: inputs must be an object")
    allowed = {"action", "name", "created_at"}
    unknown = set(inputs.keys()) - allowed
    if unknown:
        return (False, "error: unknown field(s): " + ", ".join(sorted(unknown)))
    name = inputs.get("name")
    if not isinstance(name, str) or not name.strip():
        return (False, "error: name must be a non-empty string")
    if "created_at" in inputs and inputs["created_at"] is not None and not isinstance(inputs["created_at"], str):
        return (False, "error: created_at must be a string")
    return (True, "")


def validate_get_project_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "error: inputs must be an object")
    allowed = {"action", "id"}
    unknown = set(inputs.keys()) - allowed
    if unknown:
        return (False, "error: unknown field(s): " + ", ".join(sorted(unknown)))
    if "id" not in inputs or not _is_int(inputs.get("id")):
        return (False, "error: id must be an int")
    return (True, "")


def validate_list_projects(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "error: inputs must be an object")
    allowed = {"action"}
    unknown = set(inputs.keys()) - allowed
    if unknown:
        return (False, "error: unknown field(s): " + ", ".join(sorted(unknown)))
    return (True, "")
