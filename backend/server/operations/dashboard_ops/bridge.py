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

OUTBOUND_BRIDGES = [
    {'target': 'db/artifacts', 'actions': ['count_artifacts', 'storage_bytes']},
    {'target': 'db/notes', 'actions': ['count_notes']},
    {'target': 'db/run_events', 'actions': ['list_recent', 'count_since']},
    {'target': 'db/tasks', 'actions': ['metrics_for_dashboard', 'count_tasks', 'list_tasks', 'get_task']},
]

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
