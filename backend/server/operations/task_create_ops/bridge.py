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
            "status": "string",
            "priority": "string",
            "tags": "list",
            "due_at": "string",
        },
        "required": ["title"],
        "optional": ["description", "status", "priority", "tags", "due_at"],
        "rules": [{"fn": "validate_create_task"}],
    }
]

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['count_tasks', 'create_task']}]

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
        allowed_status = {
            "backlog",
            "todo",
            "in_progress",
            "in-progress",
            "in progress",
            "done",
            "completed",
            "cancelled",
            "canceled",
            "archived",
            "active",
            "pending",
        }
        if not isinstance(status, str) or status not in allowed_status:
            return False, "status is invalid"
    priority = inputs.get("priority")
    if priority is not None:
        allowed_priority = {"low", "medium", "high", "urgent", "critical"}
        if not isinstance(priority, str) or priority not in allowed_priority:
            return False, "priority is invalid"
    tags = inputs.get("tags")
    if tags is not None:
        if not isinstance(tags, list):
            return False, "tags must be a list"
        if len(tags) > 20:
            return False, "tags must contain at most 20 items"
        for tag in tags:
            if not isinstance(tag, str):
                return False, "tags must be strings"
            if len(tag.strip()) > 50:
                return False, "each tag must be <= 50 characters"
    due_at = inputs.get("due_at")
    if due_at is not None:
        if not isinstance(due_at, str) or not due_at.strip():
            return False, "due_at must be ISO8601 or null"
        value = due_at.strip()
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return False, "due_at must be ISO8601 or null"
    return True, ""
