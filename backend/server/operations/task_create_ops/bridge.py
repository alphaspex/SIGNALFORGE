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
        "required": [],
        "optional": ["title", "description", "due_at", "priority", "status", "tags"],
        "rules": [{"fn": "validate_create_task"}],
        "handler": "create_task_http",
        "status_code_field": "status_code",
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
        "propagate_status_code": True,
        "status_code_field": "status_code",
    }
]


def validate_create_task(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    title = inputs.get("title")
    if isinstance(title, str) and len(title.strip()) > 500:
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


def create_task_http(inputs, transport):
    if isinstance(inputs, dict) and isinstance(inputs.get('title'), str) and len(inputs['title'].strip()) > 500:
        result = {'error': 'title must be <= 500 characters', 'status_code': 422}
        return (422, result)
    try:
        import importlib as _importlib
        _logic_handle = _importlib.import_module('logic').handle
    except ImportError:
        import importlib.util as _ilu
        import os as _os
        _path = _os.path.join(_os.path.dirname(__file__), 'logic.py')
        _spec = _ilu.spec_from_file_location('logic', _path)
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        _logic_handle = _mod.handle
    result = _logic_handle(inputs, transport)
    if isinstance(result, (tuple, list)) and len(result) == 2:
        status, body = result
        if not isinstance(status, int) or isinstance(status, bool):
            fallback = body.get('status_code') if isinstance(body, dict) else None
            status = fallback if isinstance(fallback, int) and not isinstance(fallback, bool) else 200
        if not isinstance(body, dict):
            body = {'value': body}
        return (status, body)
    body = result if isinstance(result, dict) else {'value': result}
    status = body.get('status_code') if isinstance(body, dict) else None
    if not isinstance(status, int) or isinstance(status, bool):
        status = 200
    return (status, body)
