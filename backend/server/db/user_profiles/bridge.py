import importlib.util
import os
import uuid

FEEDS = "db/user_profiles"
feeds = "db/user_profiles"
ALLOWED_CALLERS = ["operations/auth", "operations/profile"]
OUTBOUND_BRIDGES = []
ROUTES = []

RULES = [
    {
        "action": "get_profile_by_user_id",
        "requires": ["user_id"],
        "allow": ["operations/auth", "operations/profile"],
        "validators": [{"fn": "validate_user_id"}],
    },
    {
        "action": "upsert_profile",
        "requires": ["user_id"],
        "optional": ["first_name", "last_name", "age", "nickname"],
        "allow": ["operations/auth", "operations/profile"],
        "validators": [
            {"fn": "validate_user_id"},
            {"fn": "validate_age"},
            {"fn": "validate_optional_strings"},
        ],
    },
]

_LOGIC_MODULE = None


def validate_user_id(inputs, transport):
    user_id = inputs.get("user_id") if isinstance(inputs, dict) else None
    if not isinstance(user_id, str) or not user_id.strip():
        return (False, "invalid_user_id")
    try:
        uuid.UUID(user_id.strip())
    except Exception:
        return (False, "invalid_user_id")
    return (True, "")


def validate_age(inputs, transport):
    if not isinstance(inputs, dict) or inputs.get("age") is None:
        return (True, "")
    age = inputs.get("age")
    if isinstance(age, bool) or not isinstance(age, int):
        return (False, "invalid_age")
    if age < 0 or age > 150:
        return (False, "invalid_age")
    return (True, "")


def validate_optional_strings(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid_inputs")
    for field in ("first_name", "last_name", "nickname"):
        value = inputs.get(field)
        if value is not None and not isinstance(value, str):
            return (False, "invalid_string")
    return (True, "")


def _load_logic():
    global _LOGIC_MODULE
    if _LOGIC_MODULE is not None:
        return _LOGIC_MODULE
    logic_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logic.py")
    spec = importlib.util.spec_from_file_location("user_profiles_logic", logic_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("logic_module_not_found")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _LOGIC_MODULE = module
    return module


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return {"error": "invalid_inputs"}
    if "inputs" in inputs or "outputs" in inputs:
        return {"error": "invalid_wire_format"}
    transport = transport if isinstance(transport, dict) else {}
    caller = transport.get("caller")
    service = transport.get("service")
    if caller not in ALLOWED_CALLERS and caller is not None and service not in ALLOWED_CALLERS:
        return {"error": "forbidden_caller"}
    action = inputs.get("action") or transport.get("action")
    if action not in ("get_profile_by_user_id", "upsert_profile"):
        return {"error": "unknown_action"}
    for rule in RULES:
        if rule.get("action") != action:
            continue
        for required in rule.get("requires", []):
            if required not in inputs or inputs.get(required) is None:
                return {"error": "invalid_user_id" if required == "user_id" else "missing_required_field"}
        for validator_ref in rule.get("validators", []):
            fn_name = validator_ref.get("fn") if isinstance(validator_ref, dict) else None
            fn = globals().get(fn_name) if fn_name else None
            if fn is None:
                continue
            ok, error = fn(inputs, transport)
            if not ok:
                return {"error": error or "validation_failed"}
    cleaned = dict(inputs)
    for field in ("first_name", "last_name", "nickname"):
        if isinstance(cleaned.get(field), str):
            trimmed = cleaned[field].strip()
            cleaned[field] = trimmed if trimmed != "" else None
    if isinstance(cleaned.get("user_id"), str):
        cleaned["user_id"] = cleaned["user_id"].strip()
    logic = _load_logic()
    return logic.handle(cleaned, transport)
