ALLOWED_CALLERS = ['operations/items_bidding_voting', 'operations/moderation_finalization', 'operations/room_lifecycle']
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = [
    {"fn": "validate_create_participant", "action": "create_participant"},
    {"fn": "validate_create_participant_checked", "action": "create_participant_checked"},
    {"fn": "validate_get_by_session", "action": "get_by_session"},
    {"fn": "validate_get_by_id", "action": "get_by_id"},
    {"fn": "validate_get_by_id_in_room", "action": "get_by_id_in_room"},
    {"fn": "validate_list_by_room", "action": "list_by_room"},
    {"fn": "validate_count_by_room", "action": "count_by_room"},
    {"fn": "validate_promote_to_moderator", "action": "promote_to_moderator"},
]
ACTION_CONTRACTS = {
    "create_participant": {
        "inputs": {"display_name": "string", "role": "string", "room_id": "string", "session_token": "string"},
        "outputs": {"code?": "int", "created_at": "string", "display_name": "string", "error?": "string", "id": "string", "role": "string", "room_id": "string", "session_token": "string"},
    },
    "create_participant_checked": {
        "inputs": {"display_name": "string", "role": "string", "room_id": "string", "session_token": "string"},
        "outputs": {"code?": "int", "created_at": "string", "display_name": "string", "error?": "string", "id": "string", "role": "string", "room_id": "string", "session_token": "string"},
    },
    "promote_to_moderator": {
        "inputs": {"participant_id": "string", "room_id": "string"},
        "outputs": {"code?": "int", "created_at": "string", "display_name": "string", "error?": "string", "id": "string", "role": "string", "room_id": "string", "session_token": "string"},
    },
    "get_by_session": {
        "inputs": {"session_token": "string"},
        "outputs": {"code?": "int", "created_at?": "string", "display_name?": "string", "error?": "string", "id?": "string", "participant": "dict?", "role?": "string", "room_id?": "string", "session_token?": "string"},
    },
    "get_by_id": {
        "inputs": {"participant_id": "string"},
        "outputs": {"code?": "int", "created_at?": "string", "display_name?": "string", "error?": "string", "id?": "string", "participant": "dict?", "role?": "string", "room_id?": "string", "session_token?": "string"},
    },
    "get_by_id_in_room": {
        "inputs": {"participant_id": "string", "room_id": "string"},
        "outputs": {"code?": "int", "created_at?": "string", "display_name?": "string", "error?": "string", "id?": "string", "participant": "dict?", "role?": "string", "room_id?": "string", "session_token?": "string"},
    },
    "list_by_room": {
        "inputs": {"room_id": "string"},
        "outputs": {"participants": "list"},
    },
    "count_by_room": {
        "inputs": {"room_id": "string"},
        "outputs": {"count": "int"},
    },
}
_ALLOWED_ROLES = {"owner", "moderator", "participant", "observer"}


def _check_str(inputs, field):
    if not isinstance(inputs, dict):
        return "invalid inputs"
    if field not in inputs:
        return "missing " + field
    value = inputs[field]
    if not isinstance(value, str):
        return "invalid " + field
    trimmed = value.strip()
    if not trimmed:
        return "invalid " + field
    inputs[field] = trimmed
    return None


def _extract_action(inputs, transport):
    if isinstance(transport, dict):
        for key in ("action", "route_id"):
            value = transport.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    if isinstance(inputs, dict):
        value = inputs.get("action")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _extract_caller(transport):
    if isinstance(transport, str):
        return transport.strip()
    if isinstance(transport, dict):
        for key in ("caller", "source", "caller_id", "service", "from"):
            value = transport.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return None


def validate_create_participant(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    for field in ("room_id", "session_token", "display_name", "role"):
        err = _check_str(inputs, field)
        if err:
            return (False, err)
    if inputs["role"] not in _ALLOWED_ROLES:
        return (False, "invalid role")
    return (True, "")


def validate_create_participant_checked(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    for field in ("room_id", "session_token", "display_name", "role"):
        err = _check_str(inputs, field)
        if err:
            return (False, err)
    if inputs["role"] not in _ALLOWED_ROLES:
        return (False, "invalid role")
    return (True, "")


def validate_get_by_session(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    err = _check_str(inputs, "session_token")
    if err:
        return (False, err)
    return (True, "")


def validate_get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    err = _check_str(inputs, "participant_id")
    if err:
        return (False, err)
    return (True, "")


def validate_get_by_id_in_room(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    for field in ("room_id", "participant_id"):
        err = _check_str(inputs, field)
        if err:
            return (False, err)
    return (True, "")


def validate_list_by_room(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    err = _check_str(inputs, "room_id")
    if err:
        return (False, err)
    return (True, "")


def validate_count_by_room(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    err = _check_str(inputs, "room_id")
    if err:
        return (False, err)
    return (True, "")


def validate_promote_to_moderator(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    for field in ("room_id", "participant_id"):
        err = _check_str(inputs, field)
        if err:
            return (False, err)
    return (True, "")


def handle(inputs, transport):
    caller = _extract_caller(transport)
    if caller is not None and caller not in ALLOWED_CALLERS:
        return (False, "forbidden caller")
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    for key in list(inputs.keys()):
        value = inputs[key]
        if isinstance(value, str):
            inputs[key] = value.strip()
    action = _extract_action(inputs, transport)
    for rule in RULES:
        rule_action = rule.get("action") or rule.get("route_id")
        if rule_action is not None and action is not None and rule_action != action:
            continue
        if rule_action is not None and action is None:
            continue
        fn_name = rule.get("fn")
        fn = globals().get(fn_name)
        if fn is None:
            return (False, "invalid rule")
        ok, err = fn(inputs, transport)
        if not ok:
            return (False, err)
    return (True, "")
