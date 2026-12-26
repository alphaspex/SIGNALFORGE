ALLOWED_CALLERS = [
    "operations/room_lifecycle",
    "operations/items_bidding_voting",
    "operations/moderation_finalization",
]

OUTBOUND_BRIDGES = []

ROUTES = []

EVENT_TYPES = {
    "room_created",
    "participant_joined",
    "role_changed",
    "item_submitted",
    "item_removed",
    "bid_placed",
    "vote_cast",
    "phase_changed",
    "bidding_locked",
    "voting_locked",
    "room_closed",
    "finalized",
    "room_expired",
}

RULES = [
    {
        "action": "append_event",
        "required": ["room_id", "event_type", "created_at"],
        "types": {
            "room_id": "string non-empty",
            "actor_participant_id": "string|null",
            "actor_display_name": "string",
            "event_type": "string enum room_created|participant_joined|role_changed|item_submitted|item_removed|bid_placed|vote_cast|phase_changed|bidding_locked|voting_locked|room_closed|finalized|room_expired",
            "details": "object",
            "created_at": "string non-empty",
        },
        "defaults": {
            "actor_participant_id": None,
            "actor_display_name": "",
            "details": {},
        },
        "sanitization": [
            "strip room_id",
            "strip event_type",
            "strip created_at",
            "strip actor_display_name",
            "reject non-object details",
            "reject event_type outside enum",
        ],
        "validators": [{"fn": "validate_append_event"}],
    },
    {
        "action": "append_events_batch",
        "required": ["events"],
        "types": {
            "events": "list non-empty of append_event objects",
        },
        "sanitization": [
            "validate each element with append_event rules",
            "reject if any element invalid",
        ],
        "validators": [{"fn": "validate_append_events_batch"}],
    },
    {
        "action": "list_by_room",
        "required": ["room_id"],
        "types": {
            "room_id": "string non-empty",
        },
        "sanitization": ["strip room_id"],
        "validators": [{"fn": "validate_list_by_room"}],
    },
]


def _validate_append_event_payload(payload):
    if not isinstance(payload, dict):
        return (False, "append_event payload must be an object")
    for field in ("room_id", "event_type", "created_at", "actor_display_name"):
        if field in payload and isinstance(payload[field], str):
            payload[field] = payload[field].strip()
    for field in ("room_id", "event_type", "created_at"):
        if field not in payload:
            return (False, f"missing required field: {field}")
        if not isinstance(payload[field], str) or not payload[field]:
            return (False, f"{field} must be a non-empty string")
    if payload["event_type"] not in EVENT_TYPES:
        return (False, "event_type is outside the allowed enum")
    if "actor_participant_id" in payload:
        value = payload["actor_participant_id"]
        if value is not None and not isinstance(value, str):
            return (False, "actor_participant_id must be a string or null")
    if "actor_display_name" in payload:
        if not isinstance(payload["actor_display_name"], str):
            return (False, "actor_display_name must be a string")
    if "details" in payload:
        if not isinstance(payload["details"], dict):
            return (False, "details must be an object")
    return (True, "")


def validate_append_event(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    return _validate_append_event_payload(inputs)


def validate_append_events_batch(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if "events" not in inputs:
        return (False, "missing required field: events")
    events = inputs["events"]
    if not isinstance(events, list) or not events:
        return (False, "events must be a non-empty list")
    for index, element in enumerate(events):
        ok, message = _validate_append_event_payload(element)
        if not ok:
            return (False, f"events[{index}]: {message}")
    return (True, "")


def validate_list_by_room(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if "room_id" not in inputs:
        return (False, "missing required field: room_id")
    if isinstance(inputs["room_id"], str):
        inputs["room_id"] = inputs["room_id"].strip()
    if not isinstance(inputs["room_id"], str) or not inputs["room_id"]:
        return (False, "room_id must be a non-empty string")
    return (True, "")
