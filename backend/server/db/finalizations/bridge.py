FEEDS = "db/finalizations"
feeds = "db/finalizations"

ALLOWED_CALLERS = [
    "operations/room_lifecycle",
    "operations/items_bidding_voting",
    "operations/moderation_finalization",
]

OUTBOUND_BRIDGES = []

ROUTES = []

RULES = [
    {
        "action": "get_by_room",
        "field": "room_id",
        "type": "string",
        "required": True,
        "non_empty": True,
        "strip": True,
        "fn": "validate_get_by_room",
    },
    {
        "action": "create_if_absent",
        "field": "room_id",
        "type": "string",
        "required": True,
        "non_empty": True,
        "strip": True,
    },
    {
        "action": "create_if_absent",
        "field": "result",
        "type": "dict",
        "required": True,
    },
    {
        "action": "create_if_absent",
        "field": "created_at",
        "type": "string",
        "required": True,
        "non_empty": True,
        "strip": True,
        "fn": "validate_create_if_absent",
    },
    {
        "action": "compute_and_store",
        "field": "room_id",
        "type": "string",
        "required": True,
        "non_empty": True,
        "strip": True,
    },
    {
        "action": "compute_and_store",
        "field": "now",
        "type": "string",
        "required": True,
        "non_empty": True,
        "strip": True,
        "fn": "validate_compute_and_store",
    },
]

_KNOWN_ACTIONS = {"get_by_room", "create_if_absent", "compute_and_store"}

try:
    from . import logic
except Exception:
    logic = None


def _check_non_empty_string(inputs, field):
    if field not in inputs:
        return False, f"{field} is required"
    value = inputs[field]
    if not isinstance(value, str):
        return False, f"{field} must be a string"
    if not value.strip():
        return False, f"{field} must be non-empty"
    return True, ""


def validate_get_by_room(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be a dict"
    return _check_non_empty_string(inputs, "room_id")


def validate_create_if_absent(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be a dict"
    ok, err = _check_non_empty_string(inputs, "room_id")
    if not ok:
        return False, err
    if "result" not in inputs:
        return False, "result is required"
    if not isinstance(inputs["result"], dict):
        return False, "result must be a dict"
    return _check_non_empty_string(inputs, "created_at")


def validate_compute_and_store(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be a dict"
    ok, err = _check_non_empty_string(inputs, "room_id")
    if not ok:
        return False, err
    return _check_non_empty_string(inputs, "now")


_VALIDATORS = {
    "get_by_room": validate_get_by_room,
    "create_if_absent": validate_create_if_absent,
    "compute_and_store": validate_compute_and_store,
}


def _validate(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be a dict"
    action = inputs.get("action")
    if not isinstance(action, str) or not action.strip():
        return False, "action is required"
    action = action.strip()
    if action not in _KNOWN_ACTIONS:
        return False, f"unknown action: {action}"
    validator = _VALIDATORS.get(action)
    if validator is not None:
        return validator(inputs, transport)
    return True, ""


def handle(inputs, transport=None):
    ok, err = _validate(inputs, transport)
    if not ok:
        return False, err
    cleaned = dict(inputs)
    cleaned["action"] = cleaned["action"].strip()
    for field in ("room_id", "created_at", "now"):
        if isinstance(cleaned.get(field), str):
            cleaned[field] = cleaned[field].strip()
    _logic = logic
    if _logic is None:
        try:
            from . import logic as _imported_logic
        except Exception:
            import logic as _imported_logic
        _logic = _imported_logic
    return _logic.handle(cleaned, transport)


def bridge(inputs, transport=None):
    return handle(inputs, transport)
