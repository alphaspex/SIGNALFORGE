import importlib.util
import os

FEEDS = "db/users"
SERVICE_KEY = "db/users"
ALLOWED_CALLERS = ["operations/auth", "operations/profile"]
OUTBOUND_BRIDGES = []
ROUTES = []

RULES = [
    {"fn": "validate_caller"},
    {"fn": "validate_action"},
    {"action": "create_user", "fn": "validate_create_user"},
    {"action": "get_user_by_email", "fn": "validate_get_user_by_email"},
    {"action": "get_user_by_id", "fn": "validate_get_user_by_id"},
    {"action": "update_profile", "fn": "validate_update_profile"},
    {"action": "update_password_hash", "fn": "validate_update_password_hash"},
    {"action": "delete_user", "fn": "validate_delete_user"},
]

_ACTIONS = [
    "create_user",
    "get_user_by_email",
    "get_user_by_id",
    "update_profile",
    "update_password_hash",
    "delete_user",
]


def _caller(transport):
    if not isinstance(transport, dict):
        return None
    for key in ("caller", "source", "from", "caller_service", "service_key_caller"):
        value = transport.get(key)
        if value is not None:
            return value
    return None


def _action(inputs, transport):
    if isinstance(transport, dict) and transport.get("action"):
        return transport.get("action")
    if isinstance(inputs, dict):
        return inputs.get("action")
    return None


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_nonempty_str(value):
    return isinstance(value, str) and value.strip() != ""


def validate_caller(inputs, transport):
    caller = _caller(transport)
    if caller not in ALLOWED_CALLERS:
        return (False, "caller not allowed")
    return (True, "")


def validate_action(inputs, transport):
    action = _action(inputs, transport)
    if action not in _ACTIONS:
        return (False, "unknown action")
    return (True, "")


def validate_create_user(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_nonempty_str(inputs.get("email")):
        return (False, "email: string required non-empty")
    if not _is_nonempty_str(inputs.get("password_hash")):
        return (False, "password_hash: string required non-empty")
    return (True, "")


def validate_get_user_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not isinstance(inputs.get("email"), str):
        return (False, "email: string required")
    return (True, "")


def validate_get_user_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_int(inputs.get("id")):
        return (False, "id: int required")
    return (True, "")


def validate_update_profile(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_int(inputs.get("id")):
        return (False, "id: int required")
    for field in ("first_name", "last_name", "nickname"):
        if field in inputs and inputs.get(field) is not None and not isinstance(inputs.get(field), str):
            return (False, field + ": string? expected")
    if "age" in inputs and inputs.get("age") is not None and not _is_int(inputs.get("age")):
        return (False, "age: int? expected")
    return (True, "")


def validate_update_password_hash(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_int(inputs.get("id")):
        return (False, "id: int required")
    if not _is_nonempty_str(inputs.get("password_hash")):
        return (False, "password_hash: string required non-empty")
    return (True, "")


def validate_delete_user(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_int(inputs.get("id")):
        return (False, "id: int required")
    return (True, "")


_VALIDATORS = {
    "create_user": validate_create_user,
    "get_user_by_email": validate_get_user_by_email,
    "get_user_by_id": validate_get_user_by_id,
    "update_profile": validate_update_profile,
    "update_password_hash": validate_update_password_hash,
    "delete_user": validate_delete_user,
}


def _load_logic():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logic.py")
    spec = importlib.util.spec_from_file_location("users_logic", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    ok, err = validate_caller(inputs, transport)
    if not ok:
        return {"error": err}
    ok, err = validate_action(inputs, transport)
    if not ok:
        return {"error": err}
    action = _action(inputs, transport)
    validator = _VALIDATORS.get(action)
    if validator is not None:
        ok, err = validator(inputs, transport)
        if not ok:
            return {"error": err}
    logic = _load_logic()
    return logic.handle(inputs, transport)
