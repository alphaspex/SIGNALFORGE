# Testament: Bridge for db/todos - ALLOWED_CALLERS=['operations/todos'] only via transport call_db, no public HTTP routes. ROUTES have non-empty route_id and path starting with '/' for list_todos/create_todo/get_todo/update_todo/delete_todo mapping to logic.py handlers. RULES per-action: list_todos allow empty/None; create_todo title:str non-empty after strip; get_todo id:int reject bool/non-int/<=0; update_todo id:int and done:bool (reject int 0/1, reject title/created_at updates); delete_todo id:int. Reject disallowed callers, unknown actions, invalid payloads without executing SQL. done preserved as bool by logic.py. No SQL, no DB drivers, no server.* imports in bridge.

ALLOWED_CALLERS = ["operations/todos"]

ROUTES = [
    {"route_id": "list_todos", "path": "/list_todos", "action": "list_todos", "handler": "list_todos"},
    {"route_id": "create_todo", "path": "/create_todo", "action": "create_todo", "handler": "create_todo"},
    {"route_id": "get_todo", "path": "/get_todo", "action": "get_todo", "handler": "get_todo"},
    {"route_id": "update_todo", "path": "/update_todo", "action": "update_todo", "handler": "update_todo"},
    {"route_id": "delete_todo", "path": "/delete_todo", "action": "delete_todo", "handler": "delete_todo"},
]

RULES = [
    {"action": "list_todos", "fn": "validate_list_todos"},
    {"action": "create_todo", "fn": "validate_create_todo"},
    {"action": "get_todo", "fn": "validate_get_todo"},
    {"action": "update_todo", "fn": "validate_update_todo"},
    {"action": "delete_todo", "fn": "validate_delete_todo"},
]


def _payload(inputs):
    data = {}
    if isinstance(inputs, dict):
        data.update(inputs)
        nested = inputs.get("payload")
        if isinstance(nested, dict):
            merged = dict(nested)
            merged.update({k: v for k, v in inputs.items() if k != "payload"})
            data = merged
    return data


def _valid_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def validate_list_todos(inputs, transport):
    return (True, "")


def validate_create_todo(inputs, transport):
    data = _payload(inputs)
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return (False, "title must be a non-empty string")
    return (True, "")


def validate_get_todo(inputs, transport):
    data = _payload(inputs)
    if not _valid_id(data.get("id")):
        return (False, "id must be a positive int")
    return (True, "")


def validate_update_todo(inputs, transport):
    data = _payload(inputs)
    if "title" in data or "created_at" in data:
        return (False, "title/created_at updates not allowed")
    if not _valid_id(data.get("id")):
        return (False, "id must be a positive int")
    if not isinstance(data.get("done"), bool):
        return (False, "done must be a boolean")
    return (True, "")


def validate_delete_todo(inputs, transport):
    data = _payload(inputs)
    if not _valid_id(data.get("id")):
        return (False, "id must be a positive int")
    return (True, "")
