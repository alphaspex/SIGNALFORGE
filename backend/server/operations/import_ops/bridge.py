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
    "db/agent_profiles",
    "db/artifacts",
    "db/notes",
    "db/run_events",
    "db/settings",
    "db/tasks",
]

ALLOWED_CALLERS = ["frontend"]


def require_document_object(inputs, transport):
    if not isinstance(inputs, dict) or not isinstance(inputs.get("document"), dict):
        return (False, "document is required and must be an object")
    return (True, "")


RULES = [
    {"action": "preview_import", "fn": "require_document_object"},
    {"action": "import_document", "fn": "require_document_object"},
]
