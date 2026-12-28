ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/artifacts', 'actions': ['list_artifacts']}]

ROUTES = [
    {
        'route_id': 'artifact_list_ops.list_artifacts',
        'action': 'list_artifacts',
        'inputs': {
            'q': 'string?',
            'task_id': 'int?',
            'media_type': 'string?',
            'page': 'int?',
        },
        'outputs': {
            'error': 'string?',
            'items': 'list',
            'page': 'int',
            'page_size': 'int',
            'pages': 'int',
            'status_code': 'int',
            'total': 'int',
        },
    }
]

RULES = {
    'route_id': 'artifact_list_ops.list_artifacts',
    'action': 'list_artifacts',
    'page': 'page>=1 default 1 invalid 400',
    'page_size': 'page_size fixed 50',
}

_PROJECT_KEYS = ('id', 'task_id', 'name', 'media_type', 'size_bytes', 'created_at')


def _project_item(item):
    if not isinstance(item, dict):
        return {key: None for key in _PROJECT_KEYS}
    return {key: item.get(key) for key in _PROJECT_KEYS}


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action and isinstance(inputs, dict):
        action = inputs.get('action')
    if action is not None and action != 'list_artifacts':
        return {'status_code': 400, 'error': 'unknown action'}
    page = inputs.get('page') if isinstance(inputs, dict) else None
    if page is None:
        page = 1
    elif isinstance(page, bool) or not isinstance(page, int) or page < 1:
        return {'status_code': 400, 'error': 'page must be >= 1'}
    arguments = {'page': page, 'page_size': 50}
    q = inputs.get('q')
    if q is not None and q != '':
        arguments['q'] = q
    task_id = inputs.get('task_id')
    if task_id is not None and task_id != '':
        arguments['task_id'] = task_id
    media_type = inputs.get('media_type')
    if media_type is not None and media_type != '':
        arguments['media_type'] = media_type
    call_db = transport.get('call_db') if isinstance(transport, dict) else None
    result = call_db('db/artifacts', 'list_artifacts', arguments)
    if not isinstance(result, dict):
        return {'status_code': 400, 'error': 'invalid db result'}
    if 'error' in result and result.get('error') is not None:
        status_code = result.get('status_code', 400)
        if isinstance(status_code, bool) or not isinstance(status_code, int):
            status_code = 400
        return {'status_code': status_code, 'error': result.get('error')}
    raw_items = result.get('items') or []
    items = [_project_item(item) for item in raw_items]
    return {
        'status_code': 200,
        'items': items,
        'total': result.get('total'),
        'page': result.get('page'),
        'page_size': 50,
        'pages': result.get('pages'),
    }
