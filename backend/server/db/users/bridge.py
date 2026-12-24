ALLOWED_CALLERS = ["operations/auth", "operations/projects", "operations/tasks", "operations/comments"]

ROUTES = []

RULES = [
    {"action": "create_user", "field": "name", "not_empty": True},
    {"action": "create_user", "field": "email", "not_empty": True},
    {"action": "create_user", "field": "password_hash", "not_empty": True},
    {"action": "create_user", "field": "role", "not_empty": True},
    {"action": "create_user", "fn": "validate_create_user"},
    {"action": "get_user_by_email", "field": "email", "not_empty": True},
    {"action": "get_user_by_email", "fn": "validate_get_user_by_email"},
    {"action": "get_user_by_id", "field": "id", "type": "int"},
    {"action": "get_user_by_id", "fn": "validate_get_user_by_id"},
    {"action": "upsert_admin", "field": "name", "not_empty": True},
    {"action": "upsert_admin", "field": "email", "not_empty": True},
    {"action": "upsert_admin", "field": "password_hash", "not_empty": True},
    {"action": "upsert_admin", "fn": "validate_upsert_admin"},
]


def validate_create_user(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    for field in ("name", "email", "password_hash", "role"):
        value = inputs.get(field)
        if not isinstance(value, str) or not value.strip():
            return (False, f"{field} is required and must be a non-empty string")
    return (True, "")


def validate_get_user_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    value = inputs.get("email")
    if not isinstance(value, str) or not value.strip():
        return (False, "email is required and must be a non-empty string")
    return (True, "")


def validate_get_user_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    value = inputs.get("id")
    if isinstance(value, bool) or not isinstance(value, int):
        return (False, "id is required and must be an int")
    return (True, "")


def validate_upsert_admin(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    for field in ("name", "email", "password_hash"):
        value = inputs.get(field)
        if not isinstance(value, str) or not value.strip():
            return (False, f"{field} is required and must be a non-empty string")
    return (True, "")
