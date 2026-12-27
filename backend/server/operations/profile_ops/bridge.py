FEEDS = 'operations/profile_ops'
ROUTES = [
    {"route_id": "profile_ops.get_profile", "method": "GET", "path": "/api/profile", "action": "get_profile", "inputs": {}, "auth": "none"},
    {"route_id": "profile_ops.update_profile", "method": "PUT", "path": "/api/profile", "action": "update_profile", "inputs": {"name": "string?", "description": "string?"}, "auth": "none"},
]

OUTBOUND_BRIDGES = [{'target': 'db/agent_profiles', 'actions': ['ensure_default', 'get_profile', 'update_profile']}]

ALLOWED_CALLERS = ['frontend']


def validate_get_profile(inputs, transport):
    return (True, "")


def validate_update_profile(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    if "name" not in inputs and "description" not in inputs:
        return (False, "at least one of name/description is required")
    if "name" in inputs and inputs["name"] is not None:
        if not isinstance(inputs["name"], str):
            return (False, "name must be a string")
        if not inputs["name"].strip():
            return (False, "name must be non-empty")
        if len(inputs["name"].strip()) > 500:
            return (False, "name must be <= 500 chars")
    if "description" in inputs and inputs["description"] is not None:
        if not isinstance(inputs["description"], str):
            return (False, "description must be a string")
        if len(inputs["description"]) > 100000:
            return (False, "description must be <= 100000 chars")
    return (True, "")


RULES = [
    {"action": "get_profile", "route_id": "profile_ops.get_profile", "fn": "validate_get_profile"},
    {"action": "update_profile", "route_id": "profile_ops.update_profile", "fn": "validate_update_profile"},
]
