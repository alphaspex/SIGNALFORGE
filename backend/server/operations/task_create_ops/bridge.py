from datetime import datetime

FEEDS = 'operations/task_create_ops'


ROUTES = [
    {
        "route_id": "task_create_ops.create_task",
        "method": "POST",
        "path": "/api/tasks",
        "action": "create_task",
        "auth": "passcode",
        "inputs": {
            "title": "string",
            "description": "string",
            "due_at": "string",
            "priority": "string",
            "status": "string",
            "tags": "list",
        },
        "required": ["title"],
        "optional": ["description", "due_at", "priority", "status", "tags"],
        "rules": [{"fn": "validate_create_task"}],
    }
]

OUTBOUND_BRIDGES = ['db/tasks']

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {
        "action": "create_task",
        "route_id": "task_create_ops.create_task",
        "auth": "passcode",
        "fn": "validate_create_task",
    }
]


def validate_create_task(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    title = inputs.get("title")
    if not isinstance(title, str) or not title.strip():
        return False, "title is required"
    if len(title.strip()) > 500:
        return False, "title must be <= 500 characters"
    description = inputs.get("description")
    if description is not None:
        if not isinstance(description, str):
            return False, "description must be a string"
        if len(description) > 100000:
            return False, "description must be <= 100000 characters"
    status = inputs.get("status")
    if status is not None:
        if not isinstance(status, str):
            return False, "status is invalid"
        if status.strip():
            allowed_status = {"backlog", "queued", "in_progress", "blocked", "done", "cancelled"}
            if status.strip().lower() not in allowed_status:
                return False, "status is invalid"
    priority = inputs.get("priority")
    if priority is not None:
        if not isinstance(priority, str):
            return False, "priority is invalid"
        if priority.strip():
            allowed_priority = {"low", "medium", "high", "urgent"}
            if priority.strip().lower() not in allowed_priority:
                return False, "priority is invalid"
    tags = inputs.get("tags")
    if tags is not None and not isinstance(tags, list):
        return False, "tags must be a list"
    due_at = inputs.get("due_at")
    if due_at is not None:
        if not isinstance(due_at, str):
            return False, "due_at must be ISO8601 or null"
        if due_at.strip():
            value = due_at.strip()
            try:
                datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return False, "due_at must be ISO8601 or null"
    return True, ""
