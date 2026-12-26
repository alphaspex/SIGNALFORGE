"""Operations bridge for items_bidding_voting.

Feeds key: operations/items_bidding_voting
HTTP only (ALLOWED_CALLERS=[]). The framework passes action + path params +
JSON body fields (flattened) + session_token extracted from the
X-Session-Token header into logic.handle(inputs, transport), maps the
logic return {code, ...payload} to HTTP status=code with the JSON payload
excluding code (default 200 when no code is returned), and surfaces errors
as JSON {error, message}. Session tokens are never logged here.
Auth (401 missing/invalid, 403 cross-room/observer) and phase/role/rate
rules are enforced in logic; the validators below mirror the input-shape
rules (400 on invalid) per action.
"""


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_create_item(inputs, transport):
    data = inputs or {}
    title = data.get("title")
    if not isinstance(title, str) or not (1 <= len(title.strip()) <= 120):
        return (False, "title is required and must be 1-120 characters")
    description = data.get("description", "")
    if description is None:
        description = ""
    if not isinstance(description, str) or len(description) > 1000:
        return (False, "description must be a string of at most 1000 characters")
    category = data.get("category", "")
    if category is None:
        category = ""
    if not isinstance(category, str) or len(category) > 60:
        return (False, "category must be a string of at most 60 characters")
    base_cost = data.get("base_cost")
    if not _is_int(base_cost) or base_cost < 0:
        return (False, "base_cost is required and must be an integer >= 0")
    if "max_bid" in data and data.get("max_bid") is not None:
        max_bid = data.get("max_bid")
        if not _is_int(max_bid) or max_bid < 0 or max_bid < base_cost:
            return (False, "max_bid must be an integer >= base_cost or null")
    return (True, "")


def validate_remove_item(inputs, transport):
    data = inputs or {}
    for field in ("room_id", "item_id"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return (False, field + " is required")
    return (True, "")


def validate_place_bid(inputs, transport):
    data = inputs or {}
    for field in ("room_id", "item_id"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return (False, field + " is required")
    amount = data.get("amount")
    if not _is_int(amount) or amount <= 0:
        return (False, "amount is required and must be an integer > 0")
    return (True, "")


def validate_cast_vote(inputs, transport):
    data = inputs or {}
    for field in ("room_id", "item_id"):
        value = data.get(field)
        if not isinstance(value, str) or not value.strip():
            return (False, field + " is required")
    return (True, "")


ROUTES = [
    {
        "route_id": "create_item",
        "method": "POST",
        "path": "/api/rooms/:room_id/items",
        "action": "create_item",
        "auth": "session_token",
        "inputs": {
            "room_id": "string(path)",
            "title": "string",
            "description": "string?",
            "category": "string?",
            "base_cost": "int",
            "max_bid": "int?",
            "session_token": "string(header:X-Session-Token)",
        },
        "rules": [{"fn": "validate_create_item"}],
    },
    {
        "route_id": "remove_item",
        "method": "DELETE",
        "path": "/api/rooms/:room_id/items/:item_id",
        "action": "remove_item",
        "auth": "session_token",
        "inputs": {
            "room_id": "string(path)",
            "item_id": "string(path)",
            "session_token": "string(header:X-Session-Token)",
        },
        "rules": [{"fn": "validate_remove_item"}],
    },
    {
        "route_id": "place_bid",
        "method": "POST",
        "path": "/api/rooms/:room_id/items/:item_id/bids",
        "action": "place_bid",
        "auth": "session_token",
        "inputs": {
            "room_id": "string(path)",
            "item_id": "string(path)",
            "amount": "int",
            "session_token": "string(header:X-Session-Token)",
        },
        "rules": [{"fn": "validate_place_bid"}],
    },
    {
        "route_id": "cast_vote",
        "method": "POST",
        "path": "/api/rooms/:room_id/items/:item_id/votes",
        "action": "cast_vote",
        "auth": "session_token",
        "inputs": {
            "room_id": "string(path)",
            "item_id": "string(path)",
            "session_token": "string(header:X-Session-Token)",
        },
        "rules": [{"fn": "validate_cast_vote"}],
    },
]

OUTBOUND_BRIDGES = [
    "db/rooms:get_room",
    "db/rooms:lazy_expire",
    "db/participants:get_by_session",
    "db/participants:get_by_id_in_room",
    "db/items:create_item",
    "db/items:get_by_id_in_room",
    "db/items:remove_item",
    "db/items:list_by_room",
    "db/bids:place_bid_atomic",
    "db/bids:list_by_room",
    "db/votes:cast_vote",
    "db/votes:list_by_room",
    "db/audit_events:append_event",
    "db/finalizations:compute_and_store",
    "db/finalizations:get_by_room",
]

ALLOWED_CALLERS = []

RULES = [
    {"action": "create_item", "route_id": "create_item", "fn": "validate_create_item"},
    {"action": "remove_item", "route_id": "remove_item", "fn": "validate_remove_item"},
    {"action": "place_bid", "route_id": "place_bid", "fn": "validate_place_bid"},
    {"action": "cast_vote", "route_id": "cast_vote", "fn": "validate_cast_vote"},
]
