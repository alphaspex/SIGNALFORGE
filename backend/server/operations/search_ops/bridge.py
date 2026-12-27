FEEDS = "operations/search_ops"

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

OUTBOUND_BRIDGES = ["db/artifacts", "db/notes", "db/tasks"]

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
