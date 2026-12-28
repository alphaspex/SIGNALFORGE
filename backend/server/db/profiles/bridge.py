import importlib.util
import os

ALLOWED_CALLERS = ["operations/auth", "operations/profile"]
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = {
    "profiles.get_by_user_id": {
        "user_id": {"required": True, "type": "int"},
    },
    "profiles.upsert_by_user_id": {
        "user_id": {"required": True, "type": "int"},
        "first_name": {"required": True, "type": "string", "non_empty": True, "strip_whitespace": True},
        "last_name": {"required": True, "type": "string", "non_empty": True, "strip_whitespace": True},
        "age": {"required": True, "type": "int", "min": 1},
        "nickname": {"required": True, "type": "string", "non_empty": True, "strip_whitespace": True},
    },
}

_logic_handle_cache = None


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _get_caller(transport):
    if isinstance(transport, dict):
        return transport.get("caller")
    return getattr(transport, "caller", None)


def _load_logic_handle():
    global _logic_handle_cache
    if _logic_handle_cache is not None:
        return _logic_handle_cache
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    except NameError:
        base_dir = os.path.join("server", "db", "profiles")
    logic_path = os.path.join(base_dir, "logic.py")
    if not os.path.exists(logic_path):
        return None
    spec = importlib.util.spec_from_file_location("profiles_logic", logic_path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    handler = getattr(module, "handle", None)
    if callable(handler):
        _logic_handle_cache = handler
    return _logic_handle_cache


def _transport_logic_handle(transport):
    candidate = None
    if isinstance(transport, dict):
        candidate = transport.get("logic_handle") or transport.get("logic")
    else:
        candidate = getattr(transport, "logic_handle", None) or getattr(transport, "logic", None)
    if callable(candidate):
        return candidate
    if candidate is not None:
        handler = getattr(candidate, "handle", None)
        if callable(handler):
            return handler
    return None


def handle(inputs, transport):
    caller = _get_caller(transport)
    if caller not in ALLOWED_CALLERS:
        return (False, "caller not allowed: %r" % (caller,))
    if not isinstance(inputs, dict):
        return (False, "inputs must be a dict")
    action = inputs.get("action")
    if action not in RULES:
        return (False, "action not allowed: %r" % (action,))
    sanitized = dict(inputs)
    rules = RULES[action]
    for field, rule in rules.items():
        if rule.get("required") and field not in sanitized:
            return (False, "missing required field: %s" % (field,))
        if field not in sanitized:
            continue
        value = sanitized[field]
        if rule.get("type") == "int":
            if not _is_int(value):
                return (False, "field %s must be int" % (field,))
            if "min" in rule and value < rule["min"]:
                return (False, "field %s must be >= %s" % (field, rule["min"]))
        elif rule.get("type") == "string":
            if not isinstance(value, str):
                return (False, "field %s must be string" % (field,))
            if rule.get("strip_whitespace"):
                value = value.strip()
                sanitized[field] = value
            if rule.get("non_empty") and not value:
                return (False, "field %s must be non-empty" % (field,))
    logic_handle = _transport_logic_handle(transport)
    if logic_handle is None:
        logic_handle = _load_logic_handle()
    if logic_handle is None:
        return (False, "logic handle unavailable")
    return logic_handle(sanitized, transport)
