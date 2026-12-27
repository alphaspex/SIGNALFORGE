ROUTES = [
    {
        "route_id": "run_event_create_ops.create_run_event",
        "action": "create_run_event",
        "method": "POST",
        "path": "/api/run-events",
        "auth": "passcode",
        "inputs": {
            "task_id": "int",
            "type": "string",
            "content": "string",
            "severity": "string?",
        },
        "outputs": {
            "status_code": "int",
            "error": "string?",
            "run_event": "dict?",
            "id": "int?",
            "task_id": "int",
            "type": "string",
            "content": "string",
            "severity": "string",
            "created_at": "string",
        },
        "rules": [
            {"action": "create_run_event", "fn": "validate_create_run_event"},
        ],
    },
]

FEEDS = 'operations/run_event_create_ops'

OUTBOUND_BRIDGES = [{'target': 'db/run_events', 'actions': ['count_run_events', 'create_run_event']}, {'target': 'db/tasks', 'actions': ['get_task']}]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {"action": "create_run_event", "fn": "validate_create_run_event"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "task_id int required >0"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "type string required non-empty"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "content string required non-empty <=100000"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "severity optional enum {info,warning,error} default info else 400"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "get_task missing ->404 {error:'task not found'}"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "count_run_events>=50000 ->400 limit"},
    {"action": "create_run_event", "route_id": "run_event_create_ops.create_run_event", "check": "success 201 with {id,task_id,type,content,severity,created_at}"},
]


def validate_create_run_event(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid inputs")
    task_id = inputs.get("task_id")
    if task_id is None or isinstance(task_id, bool) or not isinstance(task_id, int):
        return (False, "task_id is required and must be an int")
    if task_id <= 0:
        return (False, "task_id must be > 0")
    type_value = inputs.get("type")
    if not isinstance(type_value, str) or not type_value.strip():
        return (False, "type is required and must be a non-empty string")
    content = inputs.get("content")
    if not isinstance(content, str) or not content.strip():
        return (False, "content is required and must be a non-empty string")
    if len(content) > 100000:
        return (False, "content must be <= 100000 characters")
    severity = inputs.get("severity")
    if severity is None or severity == "":
        inputs["severity"] = "info"
    elif not isinstance(severity, str) or severity not in {"info", "warning", "error"}:
        return (False, "severity must be one of info, warning, error")
    return (True, "")
