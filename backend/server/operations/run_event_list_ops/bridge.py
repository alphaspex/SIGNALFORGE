FEEDS = 'operations/run_event_list_ops'

ROUTES = [
    {
        "route_id": "run_event_list_ops.list_run_events",
        "method": "GET",
        "path": "/api/run-events",
        "feeds": "operations/run_event_list_ops",
        "action": "list_run_events",
        "auth": "passcode",
        "inputs": {
            "task_id": "int?",
            "type": "string?",
            "severity": "string?",
            "date_from": "string?",
            "date_to": "string?",
            "page": "int?",
        },
        "outputs": {
            "error": "string?",
            "items": "list",
            "page": "int",
            "page_size": "int",
            "pages": "int",
            "total": "int",
            "status_code": "int",
        },
    }
]

OUTBOUND_BRIDGES = [{'target': 'db/run_events', 'actions': ['list_run_events']}]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {
        "action": "list_run_events",
        "route_id": "run_event_list_ops.list_run_events",
        "auth": "passcode",
    }
]
