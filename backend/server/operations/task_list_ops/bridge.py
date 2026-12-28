ROUTES = [
    {
        "route_id": "task_list_ops.list_tasks",
        "method": "GET",
        "path": "/api/tasks",
        "action": "list_tasks",
        "auth": "passcode",
        "inputs": {
            "q": "string?",
            "status": "string?",
            "priority": "string?",
            "tag_json_substr": "string?",
            "due_state": "string?",
            "sort": "string?",
            "page": "int?",
            "page_size": "int?",
        },
        "rules": [
            {"fn": "validate_list_tasks"},
        ],
    },
]

FEEDS = 'operations/task_list_ops'

OUTBOUND_BRIDGES = ["db/tasks"]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {
        "route_id": "task_list_ops.list_tasks",
        "action": "list_tasks",
        "fn": "validate_list_tasks",
        "error_status": 400,
    },
]


def validate_list_tasks(inputs, transport):
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        return (False, "invalid inputs: expected object")
    if inputs.get("sort") is None:
        inputs["sort"] = "updated_desc"
    if inputs.get("page") is None:
        inputs["page"] = 1
    if inputs.get("page_size") is None:
        inputs["page_size"] = 50
    for field in ("q", "tag_json_substr"):
        value = inputs.get(field)
        if value is not None and not isinstance(value, str):
            return (False, "invalid %s: must be a string" % field)
    status = inputs.get("status")
    if status is not None and status not in ("todo", "in_progress", "blocked", "done"):
        return (False, "invalid status: must be one of todo, in_progress, blocked, done")
    priority = inputs.get("priority")
    if priority is not None and priority not in ("low", "medium", "high", "urgent", "normal"):
        return (False, "invalid priority: must be one of low, medium, high, urgent, normal")
    due_state = inputs.get("due_state")
    if due_state is not None and due_state not in ("overdue", "today", "upcoming", "none"):
        return (False, "invalid due_state: must be one of overdue, today, upcoming, none")
    sort = inputs.get("sort")
    if sort not in ("updated_desc", "created_desc", "due_at_asc", "priority"):
        return (False, "invalid sort: must be one of updated_desc, created_desc, due_at_asc, priority")
    page = inputs.get("page")
    if isinstance(page, bool):
        return (False, "invalid page: must be an integer >= 1")
    if isinstance(page, str):
        try:
            page = int(page)
        except ValueError:
            return (False, "invalid page: must be an integer >= 1")
        inputs["page"] = page
    if not isinstance(page, int):
        return (False, "invalid page: must be an integer >= 1")
    if page < 1:
        return (False, "invalid page: must be an integer >= 1")
    page_size = inputs.get("page_size")
    if isinstance(page_size, bool):
        return (False, "invalid page_size: must be an integer >= 1")
    if isinstance(page_size, str):
        try:
            page_size = int(page_size)
        except ValueError:
            return (False, "invalid page_size: must be an integer >= 1")
        inputs["page_size"] = page_size
    if not isinstance(page_size, int):
        return (False, "invalid page_size: must be an integer >= 1")
    if page_size < 1:
        return (False, "invalid page_size: must be an integer >= 1")
    return (True, "")
