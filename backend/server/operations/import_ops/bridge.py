FEEDS = 'operations/import_ops'

ROUTES = [
    {
        "route_id": "import_ops.preview_import",
        "method": "POST",
        "path": "/api/import/preview",
        "action": "preview_import",
        "inputs": {"document": "object"},
        "auth": "passcode",
        "rules": [{"fn": "require_document_object"}],
    },
    {
        "route_id": "import_ops.import_document",
        "method": "POST",
        "path": "/api/import",
        "action": "import_document",
        "inputs": {"document": "object"},
        "auth": "passcode",
        "rules": [{"fn": "require_document_object"}],
    },
]

OUTBOUND_BRIDGES = [
    {'target': 'db/agent_profiles', 'actions': ['clear_all', 'insert_with_id', 'ensure_default']},
    {'target': 'db/artifacts', 'actions': ['clear_all', 'insert_with_id']},
    {'target': 'db/notes', 'actions': ['clear_all', 'insert_with_id']},
    {'target': 'db/run_events', 'actions': ['clear_all', 'insert_with_id']},
    {'target': 'db/settings', 'actions': ['clear_all', 'set_many', 'ensure_defaults']},
    {'target': 'db/tasks', 'actions': ['clear_all', 'insert_with_id']},
]

ALLOWED_CALLERS = ["frontend"]


def require_document_object(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "document is required and must be an object")
    document = inputs.get("document")
    if not isinstance(document, dict):
        return (False, "document is required and must be an object")
    return (True, "")


RULES = [
    {"action": "preview_import", "fn": "require_document_object"},
    {"action": "import_document", "fn": "require_document_object"},
]
