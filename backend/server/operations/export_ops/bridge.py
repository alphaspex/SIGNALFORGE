FEEDS = 'operations/export_ops'

ROUTES = [
    {
        "route_id": "export_ops.export_all",
        "method": "GET",
        "path": "/api/export",
        "action": "export_all",
        "auth": "passcode",
        "inputs": {},
        "outputs": {
            "status_code": "int",
            "version": "int?",
            "exported_at": "string?",
            "profile": "dict?",
            "tasks": "list?",
            "run_events": "list?",
            "notes": "list?",
            "artifacts": "list?",
            "settings": "dict?",
            "error": "string?",
        },
    }
]

OUTBOUND_BRIDGES = ["db/agent_profiles", "db/artifacts", "db/notes", "db/run_events", "db/settings", "db/tasks"]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {
        "action": "export_all",
        "route_id": "export_ops.export_all",
        "auth": "passcode",
        "inputs": {},
        "outputs": {
            "status_code": "int",
            "version": "int?",
            "exported_at": "string?",
            "profile": "dict?",
            "tasks": "list?",
            "run_events": "list?",
            "notes": "list?",
            "artifacts": "list?",
            "settings": "dict?",
            "error": "string?",
        },
    }
]
