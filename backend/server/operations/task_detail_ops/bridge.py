FEEDS = 'operations/task_detail_ops'
ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = ['db/artifacts', 'db/run_events', 'db/tasks']

ROUTES = [
    {
        'route_id': 'task_detail_ops.get_task',
        'method': 'GET',
        'path': '/api/tasks/{id}',
        'action': 'get_task',
        'inputs': {'id': 'int'},
        'auth': 'passcode',
    },
    {
        'route_id': 'task_detail_ops.update_task',
        'method': 'PUT',
        'path': '/api/tasks/{id}',
        'action': 'update_task',
        'inputs': {
            'id': 'int',
            'title': 'string?',
            'description': 'string?',
            'status': 'string?',
            'priority': 'string?',
            'tags': 'list?',
            'due_at': 'string?',
        },
        'auth': 'passcode',
    },
]

RULES = [
    {
        'action': 'get_task',
        'auth': 'passcode',
        'id': 'int>0 else 400',
        'not_found': '404 {status_code:404,task:{},counts:{run_events:0,artifacts:0}} no error key',
    },
    {
        'action': 'update_task',
        'auth': 'passcode',
        'id': 'int>0 else 400',
        'partial': ['title', 'description', 'status', 'priority', 'tags', 'due_at'],
        'due_at': 'may be null',
        'not_found': '404 {status_code:404,task:{},counts:{run_events:0,artifacts:0}} no error key',
        'validation': 'same as create',
    },
]


def _action_from_transport(transport):
    if isinstance(transport, dict):
        action = transport.get('action')
        if action:
            return action
        route_id = transport.get('route_id')
        if route_id:
            for route in ROUTES:
                if route.get('route_id') == route_id:
                    return route.get('action')
        route = transport.get('route')
        if isinstance(route, dict):
            if route.get('action'):
                return route.get('action')
            for candidate in ROUTES:
                if candidate.get('route_id') == route.get('route_id'):
                    return candidate.get('action')
    elif transport is not None:
        action = getattr(transport, 'action', None)
        if action:
            return action
        route_id = getattr(transport, 'route_id', None)
        if route_id:
            for route in ROUTES:
                if route.get('route_id') == route_id:
                    return route.get('action')
    return None


def _normalize_inputs(inputs, action=None):
    normalized = dict(inputs or {})
    if action and not normalized.get('action'):
        normalized['action'] = action
    raw_id = normalized.get('id')
    if isinstance(raw_id, str):
        try:
            normalized['id'] = int(raw_id)
        except ValueError:
            pass
    return normalized


def handle(inputs, transport=None, action=None):
    resolved_action = action or _action_from_transport(transport) or (inputs or {}).get('action')
    normalized = _normalize_inputs(inputs, action=resolved_action)
    from . import logic
    return logic.handle(normalized, transport)
