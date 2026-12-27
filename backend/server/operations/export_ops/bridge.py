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

OUTBOUND_BRIDGES = [{'target': 'db/agent_profiles', 'actions': ['list_all']}, {'target': 'db/artifacts', 'actions': ['list_all']}, {'target': 'db/notes', 'actions': ['list_all']}, {'target': 'db/run_events', 'actions': ['list_all']}, {'target': 'db/settings', 'actions': ['get_all']}, {'target': 'db/tasks', 'actions': ['list_all']}]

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
