ROUTES = [
    {
        "route_id": "search_ops.search",
        "method": "GET",
        "path": "/api/search",
        "action": "search",
        "feeds": "operations/search_ops",
        "inputs": {"q": "string"},
        "auth": "passcode",
    },
]

OUTBOUND_BRIDGES = [
    {"target": "db/artifacts", "actions": ["search_artifacts"]},
    {"target": "db/notes", "actions": ["search_notes"]},
    {"target": "db/tasks", "actions": ["search_tasks"]},
]

ALLOWED_CALLERS = ["frontend"]

RULES = {
    "search": {
        "auth": "passcode",
        "inputs": {"q": "string"},
        "outputs": {
            "status_code": "int",
            "tasks": "list?",
            "notes": "list?",
            "artifacts": "list?",
            "error": "string?",
        },
        "route_id": "search_ops.search",
        "method": "GET",
        "path": "/api/search",
    },
}
