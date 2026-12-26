import inspect

ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
OUTBOUND_BRIDGES = []
ROUTES = {}

RULES = [
    {"action": "place_bid_atomic", "fn": "validate_place_bid_atomic"},
    {"action": "list_by_room", "fn": "validate_list_by_room"},
    {"action": "list_by_item", "fn": "validate_list_by_item"},
    {"action": "get_highest_by_item", "fn": "validate_get_highest_by_item"},
    {"action": "get_highest_per_item", "fn": "validate_get_highest_per_item"},
    {"action": "sum_winning_by_participant", "fn": "validate_sum_winning_by_participant"},
]


def _caller_from_transport(transport):
    if isinstance(transport, str):
        value = transport.strip()
        return value if value else None
    if isinstance(transport, dict):
        for key in ("caller", "caller_id", "source", "caller_service", "service", "from"):
            value = transport.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def _check_caller(transport):
    caller = _caller_from_transport(transport)
    if caller is not None and caller not in ALLOWED_CALLERS:
        return (False, "caller not allowed: " + caller)
    return (True, "")


def _require_str(inputs, field):
    if field not in inputs:
        return "missing required field: " + field
    value = inputs[field]
    if not isinstance(value, str):
        return "field must be a string: " + field
    value = value.strip()
    if not value:
        return "field must be non-empty: " + field
    inputs[field] = value
    return None


def validate_place_bid_atomic(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return (False, err)
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    for field in ("room_id", "item_id", "bidder_participant_id", "now"):
        err = _require_str(inputs, field)
        if err:
            return (False, err)
    if "amount" not in inputs:
        return (False, "missing required field: amount")
    amount = inputs["amount"]
    if isinstance(amount, bool) or not isinstance(amount, int):
        return (False, "field must be an int: amount")
    if "id" in inputs:
        err = _require_str(inputs, "id")
        if err:
            return (False, err)
    return (True, "")


def validate_list_by_room(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return (False, err)
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    err = _require_str(inputs, "room_id")
    if err:
        return (False, err)
    return (True, "")


def validate_list_by_item(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return (False, err)
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    err = _require_str(inputs, "item_id")
    if err:
        return (False, err)
    return (True, "")


def validate_get_highest_by_item(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return (False, err)
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    err = _require_str(inputs, "item_id")
    if err:
        return (False, err)
    return (True, "")


def validate_get_highest_per_item(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return (False, err)
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    err = _require_str(inputs, "room_id")
    if err:
        return (False, err)
    return (True, "")


def validate_sum_winning_by_participant(inputs, transport):
    ok, err = _check_caller(transport)
    if not ok:
        return (False, err)
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    err = _require_str(inputs, "room_id")
    if err:
        return (False, err)
    return (True, "")


_VALIDATORS = {
    "place_bid_atomic": validate_place_bid_atomic,
    "list_by_room": validate_list_by_room,
    "list_by_item": validate_list_by_item,
    "get_highest_by_item": validate_get_highest_by_item,
    "get_highest_per_item": validate_get_highest_per_item,
    "sum_winning_by_participant": validate_sum_winning_by_participant,
}


def _call_logic(fn, action, inputs, transport):
    try:
        params = [p for p in inspect.signature(fn).parameters.values() if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.VAR_POSITIONAL)]
    except (ValueError, TypeError):
        params = []
    if any(p.kind == inspect.Parameter.VAR_POSITIONAL for p in params):
        return fn(action, inputs, transport)
    if len(params) >= 3:
        return fn(action, inputs, transport)
    if len(params) == 2:
        return fn(action, inputs)
    if len(params) == 1:
        return fn(inputs)
    return fn(action, inputs, transport)


def handle(action, inputs=None, transport=None, logic_handle=None):
    # Flexible calling: handle(action, inputs, transport) or handle(inputs, transport)
    if isinstance(action, dict) and (inputs is None or isinstance(inputs, dict)):
        # action arg is actually inputs dict
        maybe_transport = inputs if isinstance(inputs, dict) else transport
        data = action
        act = data.get("action") if isinstance(data, dict) else None
        if isinstance(maybe_transport, dict) and act is None:
            act = maybe_transport.get("action")
        transport = maybe_transport
        inputs = data
        action = act
    if isinstance(inputs, dict) and isinstance(action, dict):
        transport = inputs
        inputs = action
        action = transport.get("action") if isinstance(transport, dict) else None
    if not isinstance(action, str) or not action.strip():
        return {"error": "missing action", "code": 400}
    action = action.strip()
    if not isinstance(inputs, dict):
        return {"error": "inputs must be an object", "code": 400}
    caller = _caller_from_transport(transport)
    if caller is not None and caller not in ALLOWED_CALLERS:
        return {"error": "caller not allowed: " + caller, "code": 403}
    validator = _VALIDATORS.get(action)
    if validator is None:
        return {"error": "unknown action: " + action, "code": 400}
    sanitized = dict(inputs)
    ok, err = validator(sanitized, transport)
    if not ok:
        return {"error": err, "code": 400}
    candidate = logic_handle
    if candidate is None and isinstance(transport, dict):
        candidate = transport.get("logic_handle") or transport.get("logic")
    if candidate is None:
        return {"error": "logic unavailable", "code": 500}
    fn = getattr(candidate, "handle", candidate)
    return _call_logic(fn, action, sanitized, transport)


dispatch = handle
