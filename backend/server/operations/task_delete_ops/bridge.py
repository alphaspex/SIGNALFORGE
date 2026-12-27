FEEDS = 'operations/task_delete_ops'

ROUTES = [
    {
        "route_id": "task_delete_ops.delete_task",
        "method": "DELETE",
        "path": "/api/tasks/{id}",
        "action": "delete_task",
        "inputs": {"id": "int"},
        "auth": "passcode",
    }
]

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['get_task', 'delete_task']}]

ALLOWED_CALLERS = ["frontend"]


def validate_delete_task_id(inputs, transport):
    try:
        value = inputs.get("id") if isinstance(inputs, dict) else None
        if isinstance(value, bool):
            return (False, "id int>0 else 400")
        task_id = int(value)
    except (TypeError, ValueError):
        return (False, "id int>0 else 400")
    if task_id <= 0:
        return (False, "id int>0 else 400")
    return (True, "")


RULES = [
    {"action": "delete_task", "route_id": "task_delete_ops.delete_task", "rule": "id int>0 else 400"},
    {"action": "delete_task", "route_id": "task_delete_ops.delete_task", "rule": "task must exist via db/tasks get_task else 404 {error}"},
    {"action": "delete_task", "route_id": "task_delete_ops.delete_task", "rule": "delete via db/tasks delete_task (FK cascade run_events, artifacts.task_id SET NULL)"},
    {"action": "delete_task", "route_id": "task_delete_ops.delete_task", "rule": "success 200 {deleted:true,id}"},
    {"action": "delete_task", "route_id": "task_delete_ops.delete_task", "fn": "validate_delete_task_id"},
]
