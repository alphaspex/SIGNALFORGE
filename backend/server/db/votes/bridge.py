try:
    from . import logic
except Exception:
    try:
        import logic
    except Exception:
        import os
        import importlib.util
        _logic_path = os.path.join(os.path.dirname(__file__), "logic.py")
        _spec = importlib.util.spec_from_file_location("votes_logic", _logic_path)
        logic = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(logic)


ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = [
    {"action": "cast_vote", "fn": "validate_cast_vote"},
    {"action": "list_by_room", "fn": "validate_list_by_room"},
    {"action": "count_by_item", "fn": "validate_count_by_item"},
    {"action": "counts_by_room", "fn": "validate_counts_by_room"},
]


def _validate_fields(inputs, fields):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    for field in fields:
        if field not in inputs:
            return (False, f"{field} is required")
        value = inputs[field]
        if not isinstance(value, str):
            return (False, f"{field} must be a string")
        if not value.strip():
            return (False, f"{field} must be non-empty")
    return (True, "")


def validate_cast_vote(inputs, transport):
    return _validate_fields(inputs, ["room_id", "item_id", "voter_participant_id"])


def validate_list_by_room(inputs, transport):
    return _validate_fields(inputs, ["room_id"])


def validate_count_by_item(inputs, transport):
    return _validate_fields(inputs, ["item_id"])


def validate_counts_by_room(inputs, transport):
    return _validate_fields(inputs, ["room_id"])


_ACTION_FIELDS = {
    "cast_vote": ["room_id", "item_id", "voter_participant_id"],
    "list_by_room": ["room_id"],
    "count_by_item": ["item_id"],
    "counts_by_room": ["room_id"],
}

_ACTION_VALIDATORS = {
    "cast_vote": validate_cast_vote,
    "list_by_room": validate_list_by_room,
    "count_by_item": validate_count_by_item,
    "counts_by_room": validate_counts_by_room,
}


def handle(inputs, transport=None):
    if not isinstance(inputs, dict):
        return {"ok": False, "error": "inputs must be an object", "status": 400}
    action = inputs.get("action")
    if not isinstance(action, str) or action not in _ACTION_FIELDS:
        return {"ok": False, "error": "unknown or missing action", "status": 400}
    validator = _ACTION_VALIDATORS[action]
    ok, error = validator(inputs, transport)
    if not ok:
        return {"ok": False, "error": error, "status": 400}
    cleaned = {"action": action}
    for field in _ACTION_FIELDS[action]:
        cleaned[field] = inputs[field].strip()
    return logic.handle(cleaned, transport)
