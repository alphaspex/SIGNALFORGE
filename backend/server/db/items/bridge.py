"""Bridge for db/items.

Guards every incoming call for the items logic module.
No HTTP routes are exposed; ROUTES is intentionally empty.
This module performs no direct imports of other modules;
delegation to the logic handler is performed by the bridge
runtime after validation.
"""

FEEDS = "db/items"
SERVICE_KEY = "db/items"
ALLOWED_CALLERS = [
    "operations/room_lifecycle",
    "operations/items_bidding_voting",
    "operations/moderation_finalization",
]
OUTBOUND_BRIDGES = []
ROUTES = []


def _is_non_empty_str(value):
    return isinstance(value, str) and value.strip() != ""


def _is_int_not_bool(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_create_item(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_non_empty_str(inputs.get("room_id")):
        return (False, "room_id is required and must be a non-empty string")
    if not _is_non_empty_str(inputs.get("submitter_participant_id")):
        return (False, "submitter_participant_id is required and must be a non-empty string")
    title = inputs.get("title")
    if not isinstance(title, str):
        return (False, "title is required and must be a string")
    trimmed_title = title.strip()
    if len(trimmed_title) < 1 or len(trimmed_title) > 120:
        return (False, "title must be 1-120 characters after trimming")
    base_cost = inputs.get("base_cost")
    if not _is_int_not_bool(base_cost):
        return (False, "base_cost is required and must be an integer")
    if base_cost < 0:
        return (False, "base_cost must be >= 0")
    if "description" in inputs and inputs.get("description") is not None:
        description = inputs.get("description")
        if not isinstance(description, str):
            return (False, "description must be a string")
        if len(description) > 1000:
            return (False, "description must be <= 1000 characters")
    elif "description" in inputs and inputs.get("description") is None:
        return (False, "description must be a string")
    if "category" in inputs and inputs.get("category") is not None:
        category = inputs.get("category")
        if not isinstance(category, str):
            return (False, "category must be a string")
        if len(category) > 60:
            return (False, "category must be <= 60 characters")
    elif "category" in inputs and inputs.get("category") is None:
        return (False, "category must be a string")
    if "max_bid" in inputs and inputs.get("max_bid") is not None:
        max_bid = inputs.get("max_bid")
        if not _is_int_not_bool(max_bid):
            return (False, "max_bid must be an integer or None")
        if max_bid < base_cost:
            return (False, "max_bid must be >= base_cost")
    return (True, "")


def validate_get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_non_empty_str(inputs.get("item_id")):
        return (False, "item_id is required and must be a non-empty string")
    return (True, "")


def validate_get_by_id_in_room(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_non_empty_str(inputs.get("room_id")):
        return (False, "room_id is required and must be a non-empty string")
    if not _is_non_empty_str(inputs.get("item_id")):
        return (False, "item_id is required and must be a non-empty string")
    return (True, "")


def validate_list_by_room(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_non_empty_str(inputs.get("room_id")):
        return (False, "room_id is required and must be a non-empty string")
    return (True, "")


def validate_remove_item(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "inputs must be an object")
    if not _is_non_empty_str(inputs.get("room_id")):
        return (False, "room_id is required and must be a non-empty string")
    if not _is_non_empty_str(inputs.get("item_id")):
        return (False, "item_id is required and must be a non-empty string")
    return (True, "")


RULES = [
    {"action": "create_item", "fn": "validate_create_item"},
    {"action": "get_by_id", "fn": "validate_get_by_id"},
    {"action": "get_by_id_in_room", "fn": "validate_get_by_id_in_room"},
    {"action": "list_by_room", "fn": "validate_list_by_room"},
    {"action": "remove_item", "fn": "validate_remove_item"},
]

ACTIONS = [
    "create_item",
    "get_by_id",
    "get_by_id_in_room",
    "list_by_room",
    "remove_item",
]


__all__ = [
    "FEEDS",
    "SERVICE_KEY",
    "ALLOWED_CALLERS",
    "OUTBOUND_BRIDGES",
    "ROUTES",
    "RULES",
    "ACTIONS",
    "validate_create_item",
    "validate_get_by_id",
    "validate_get_by_id_in_room",
    "validate_list_by_room",
    "validate_remove_item",
]
