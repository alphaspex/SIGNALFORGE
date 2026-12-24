# Testament: Bridge for db/todos - ALLOWED_CALLERS=['operations/todos'] only via transport call_db, no public HTTP routes. ROUTES=[] empty. RULES per-action: list_todos allow empty/None; create_todo title:str non-empty after strip; get_todo id:int reject bool/non-int/<=0; update_todo id:int and done:bool (reject int 0/1, reject title/created_at updates); delete_todo id:int. Reject disallowed callers, unknown actions, invalid payloads without executing SQL. done preserved as bool by logic.py. No SQL, no DB drivers, no server.* imports in bridge.

FEEDS = "db/todos"

ALLOWED_CALLERS = ["operations/todos"]

OUTBOUND_BRIDGES = []

ROUTES = []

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
    action = transport.get('action') if isinstance(transport, dict) else inputs.get('action') if isinstance(inputs, dict) else None
    if action is not None and action != 'list_todos':
        return (True, '')
    return (True, "")


def validate_create_todo(inputs, transport):
    action = transport.get('action') if isinstance(transport, dict) else inputs.get('action') if isinstance(inputs, dict) else None
    if action is not None and action != 'create_todo':
        return (True, '')
    data = _payload(inputs)
    title = data.get("title")
    if not isinstance(title, str) or not title.strip() or len(title.strip()) > 100:
        return (False, "title must be a non-empty string with stripped length 1-100")
    return (True, "")


def validate_get_todo(inputs, transport):
    action = transport.get('action') if isinstance(transport, dict) else inputs.get('action') if isinstance(inputs, dict) else None
    if action is not None and action != 'get_todo':
        return (True, '')
    data = _payload(inputs)
    if not _valid_id(data.get("id")):
        return (False, "id must be a positive int")
    return (True, "")


def validate_update_todo(inputs, transport):
    action = transport.get('action') if isinstance(transport, dict) else inputs.get('action') if isinstance(inputs, dict) else None
    if action is not None and action != 'update_todo':
        return (True, '')
    data = _payload(inputs)
    if "title" in data or "created_at" in data:
        return (False, "title/created_at updates not allowed")
    if not _valid_id(data.get("id")):
        return (False, "id must be a positive int")
    if not isinstance(data.get("done"), bool):
        return (False, "done must be a boolean")
    return (True, "")


def validate_delete_todo(inputs, transport):
    action = transport.get('action') if isinstance(transport, dict) else inputs.get('action') if isinstance(inputs, dict) else None
    if action is not None and action != 'delete_todo':
        return (True, '')
    data = _payload(inputs)
    if not _valid_id(data.get("id")):
        return (False, "id must be a positive int")
    return (True, "")
