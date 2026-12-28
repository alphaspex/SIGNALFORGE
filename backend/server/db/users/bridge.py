"""Bridge for db/users.

Guards every incoming call to server/db/users/logic.py.
SERVICE_KEY/FEEDS = 'db/users'
ALLOWED_CALLERS = ['operations/auth', 'operations/profile'] (deny all others,
including frontend direct access and empty caller).
OUTBOUND_BRIDGES = [] (no outbound calls)
ROUTES = [] (no HTTP routes exposed by db/users)

Security note: password_hash is only returned via users.get_by_email to an
allowed backend caller (operations/auth), never to frontend. Frontend direct
access is denied by ALLOWED_CALLERS enforcement in handle().
"""

SERVICE_KEY = "db/users"
FEEDS = "db/users"
ALLOWED_CALLERS = ["operations/auth", "operations/profile"]
OUTBOUND_BRIDGES = []
ROUTES = []


def _get_caller(transport):
    if transport is None:
        return ""
    if isinstance(transport, str):
        return transport
    if isinstance(transport, dict):
        caller = transport.get("caller", "")
        return caller if isinstance(caller, str) else ""
    caller = getattr(transport, "caller", "")
    return caller if isinstance(caller, str) else ""


def _validate_email_value(email):
    if not isinstance(email, str):
        return False, "email must be a string"
    cleaned = email.strip()
    if not cleaned:
        return False, "email must be non-empty"
    if len(cleaned) > 320:
        return False, "email must be at most 320 characters"
    if "@" not in cleaned:
        return False, "email must contain @"
    if cleaned.startswith("@") or cleaned.endswith("@"):
        return False, "email format invalid"
    if any(ch.isspace() for ch in cleaned):
        return False, "email must not contain whitespace"
    return True, ""


def validate_users_create(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    if inputs.get("action") != "users.create":
        return False, "action must be users.create"
    allowed_keys = {"action", "email", "password_hash"}
    extra = set(inputs.keys()) - allowed_keys
    if extra:
        return False, "unknown keys: " + ",".join(sorted(extra))
    if "email" not in inputs:
        return False, "email is required"
    ok, message = _validate_email_value(inputs.get("email"))
    if not ok:
        return False, message
    inputs["email"] = inputs["email"].strip()
    if "password_hash" not in inputs:
        return False, "password_hash is required"
    password_hash = inputs.get("password_hash")
    if not isinstance(password_hash, str):
        return False, "password_hash must be a string"
    if not password_hash.strip():
        return False, "password_hash must be non-empty"
    if len(password_hash) < 10:
        return False, "password_hash must be at least 10 characters"
    return True, ""


def validate_users_get_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    if inputs.get("action") != "users.get_by_email":
        return False, "action must be users.get_by_email"
    allowed_keys = {"action", "email"}
    extra = set(inputs.keys()) - allowed_keys
    if extra:
        return False, "unknown keys: " + ",".join(sorted(extra))
    if "email" not in inputs:
        return False, "email is required"
    ok, message = _validate_email_value(inputs.get("email"))
    if not ok:
        return False, message
    inputs["email"] = inputs["email"].strip()
    return True, ""


def validate_users_get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    if inputs.get("action") != "users.get_by_id":
        return False, "action must be users.get_by_id"
    allowed_keys = {"action", "id"}
    extra = set(inputs.keys()) - allowed_keys
    if extra:
        return False, "unknown keys: " + ",".join(sorted(extra))
    if "id" not in inputs:
        return False, "id is required"
    value = inputs.get("id")
    if isinstance(value, bool) or not isinstance(value, int):
        return False, "id must be an int"
    if value <= 0:
        return False, "id must be > 0"
    return True, ""


RULES = [
    {"action": "users.create", "fn": "validate_users_create"},
    {"action": "users.get_by_email", "fn": "validate_users_get_by_email"},
    {"action": "users.get_by_id", "fn": "validate_users_get_by_id"},
]

_VALIDATORS = {
    "validate_users_create": validate_users_create,
    "validate_users_get_by_email": validate_users_get_by_email,
    "validate_users_get_by_id": validate_users_get_by_id,
}


def handle(inputs, transport, logic=None):
    caller = _get_caller(transport)
    if not caller or caller not in ALLOWED_CALLERS:
        return {"ok": False, "error": "forbidden"}
    if not isinstance(inputs, dict):
        return {"ok": False, "error": "invalid_input", "message": "inputs must be an object"}
    action = inputs.get("action")
    if not isinstance(action, str) or not action:
        return {"ok": False, "error": "invalid_input", "message": "action is required"}
    matched = [rule for rule in RULES if rule.get("action") == action]
    if not matched:
        return {"ok": False, "error": "invalid_input", "message": "unknown action"}
    for rule in matched:
        fn_name = rule.get("fn")
        validator = _VALIDATORS.get(fn_name)
        if validator is None:
            validator = globals().get(fn_name)
        if validator is None:
            return {"ok": False, "error": "invalid_input", "message": "validator missing: " + str(fn_name)}
        ok, message = validator(inputs, transport)
        if not ok:
            return {"ok": False, "error": "invalid_input", "message": str(message)}
    resolved_logic = logic
    if resolved_logic is None:
        resolved_logic = globals().get("logic")
    if resolved_logic is None and transport is not None:
        if isinstance(transport, dict):
            resolved_logic = transport.get("logic")
        else:
            resolved_logic = getattr(transport, "logic", None)
    if resolved_logic is None:
        return {"ok": False, "error": "logic_unavailable", "message": "logic handle not available"}
    logic_handle = getattr(resolved_logic, "handle", None)
    if callable(logic_handle):
        return logic_handle(inputs, transport)
    if callable(resolved_logic):
        return resolved_logic(inputs, transport)
    return {"ok": False, "error": "logic_unavailable", "message": "logic handle not available"}
