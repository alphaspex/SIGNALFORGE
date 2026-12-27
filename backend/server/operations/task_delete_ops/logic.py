ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['get_task', 'delete_task']}]

RULES = {'delete_task': ['id must be int >0 else 400', 'get_task via db/tasks else 404', 'delete_task via db/tasks on success', 'no request body required']}

ROUTES = [{'route_id': 'task_delete_ops.delete_task', 'method': 'DELETE', 'path': '/api/tasks/{id}', 'action': 'delete_task', 'auth': 'passcode', 'inputs': {'id': 'int'}}]


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    # Only action is delete_task; dispatch on transport action or inputs action if present.
    # No body required; ignore any other inputs.
    task_id = inputs.get('id')
    # Validation: must be int (bool is not valid) and >0, no DB calls on failure.
    if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
        return {'error': 'id must be a positive integer', 'status_code': 400}
    call_db = transport.get('call_db')
    # Existence check via db/tasks get_task
    try:
        existing = call_db('db/tasks', 'get_task', {'id': task_id})
    except Exception:
        return {'error': 'task not found', 'status_code': 404}
    if not existing or not isinstance(existing, dict) or 'error' in existing or 'id' not in existing:
        return {'error': 'task not found', 'status_code': 404}
    # Delete via db/tasks delete_task
    try:
        result = call_db('db/tasks', 'delete_task', {'id': task_id})
    except Exception:
        return {'error': 'task not found', 'status_code': 404}
    if isinstance(result, dict) and result.get('deleted') is False:
        err = result.get('error') or 'task not found'
        return {'error': err, 'status_code': 404}
    if not result:
        return {'error': 'task not found', 'status_code': 404}
    # deleted true or result present without deleted==False -> success
    return {'deleted': True, 'id': task_id, 'status_code': 200}
