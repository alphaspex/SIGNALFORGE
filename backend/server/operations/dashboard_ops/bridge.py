FEEDS = 'operations/dashboard_ops'

ROUTES = [
    {
        "route_id": "dashboard_ops.get_dashboard",
        "method": "GET",
        "path": "/api/dashboard",
        "action": "get_dashboard",
        "inputs": {},
        "auth": "passcode",
    },
]

OUTBOUND_BRIDGES = ["db/artifacts", "db/notes", "db/run_events", "db/tasks"]

ALLOWED_CALLERS = ["frontend"]

RULES = {
    "get_dashboard": {
        "auth": "passcode",
        "inputs": {},
        "method": "GET",
        "path": "/api/dashboard",
        "outputs": "dict",
    },
}
