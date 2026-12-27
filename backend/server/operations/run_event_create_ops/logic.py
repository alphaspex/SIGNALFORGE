from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [
    {'target': 'db/tasks', 'actions': ['get_task']},
    {'target': 'db/run_events', 'actions': ['count_run_events', 'create_run_event']},
]

ROUTES = {
    'create_run_event': {
        'inputs': {
            'task_id': 'int',
            'type': 'string',
            'content': 'string',
            'severity': 'string?',
        },
        'outputs': {
            'status_code': 'int',
            'error': 'string?',
            'run_event': 'dict?',
            'id': 'int?',
            'task_id': 'int',
            'type': 'string',
            'content': 'string',
            'severity': 'string',
            'created_at': 'string',
        },
    }
}

RULES = {
    'create_run_event': (
        'create_run_event requires task_id (int > 0), type (non-empty string, stored stripped), '
        'and content (non-empty string, max length 100000, stored as provided). '
        'severity is optional, defaults to info, lowercased and must be one of '
        'info, warning, error. Returns 404 if task not found, '
        '400 if run event limit reached (50000), and 201 on success with run_event.'
    )
}

_SEVERITIES = {'info', 'warning', 'error'}


def _error(status_code, message):
    return {'status_code': status_code, 'error': message}


def _extract_task(result):
    if not isinstance(result, dict) or not result:
        return None
    task = result.get('task')
    if isinstance(task, dict) and task:
        return task
    if 'id' in result:
        return result
    return None


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return _error(400, 'inputs must be a dict')
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if action != 'create_run_event':
        return _error(400, 'unknown action')

    # Validation BEFORE any DB call
    if 'task_id' not in inputs or inputs.get('task_id') is None:
        return _error(400, 'task_id is required')
    task_id = inputs.get('task_id')
    if type(task_id) is not int:
        return _error(400, 'task_id must be an int')
    if task_id <= 0:
        return _error(400, 'task_id must be > 0')

    if 'type' not in inputs or inputs.get('type') is None:
        return _error(400, 'type is required')
    type_raw = inputs.get('type')
    if not isinstance(type_raw, str):
        return _error(400, 'type must be a string')
    type_value = type_raw.strip()
    if not type_value:
        return _error(400, 'type must be a non-empty string')

    if 'content' not in inputs or inputs.get('content') is None:
        return _error(400, 'content is required')
    content = inputs.get('content')
    if not isinstance(content, str):
        return _error(400, 'content must be a string')
    if not content.strip():
        return _error(400, 'content must be a non-empty string')
    if len(content) > 100000:
        return _error(400, 'content must be at most 100000 characters')

    severity_raw = inputs.get('severity', None)
    if severity_raw is None:
        severity_value = 'info'
    elif isinstance(severity_raw, str) and severity_raw.strip() == '':
        severity_value = 'info'
    elif not isinstance(severity_raw, str):
        return _error(400, 'severity must be a string')
    else:
        severity_value = severity_raw.strip().lower()
        if not severity_value:
            severity_value = 'info'
        elif severity_value not in _SEVERITIES:
            return _error(400, 'severity must be one of info, warning, error')

    try:
        call_db = transport['call_db']

        # 1) Verify task exists
        task_result = call_db('db/tasks', 'get_task', {'id': task_id})
        task = _extract_task(task_result)
        if task is None:
            return _error(404, 'task not found')

        # 2) Enforce limit
        count_result = call_db('db/run_events', 'count_run_events', {})
        count = 0
        if isinstance(count_result, dict):
            count = count_result.get('count', 0)
        try:
            count = int(count)
        except Exception:
            count = 0
        if count >= 50000:
            return _error(400, 'run event limit reached')

        # 3) Create run event
        created_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        create_result = call_db('db/run_events', 'create_run_event', {
            'task_id': task_id,
            'type': type_value,
            'content': content,
            'severity': severity_value,
            'created_at': created_at,
        })
    except Exception as e:
        return _error(400, str(e))

    extracted = {}
    if isinstance(create_result, dict):
        candidate = create_result.get('run_event')
        if isinstance(candidate, dict):
            extracted = candidate
        elif 'id' in create_result:
            extracted = create_result
        else:
            extracted = {}

    run_event = {
        'id': extracted.get('id') if isinstance(extracted, dict) else None,
        'task_id': extracted.get('task_id', task_id) if isinstance(extracted, dict) else task_id,
        'type': extracted.get('type', type_value) if isinstance(extracted, dict) else type_value,
        'content': extracted.get('content', content) if isinstance(extracted, dict) else content,
        'severity': extracted.get('severity', severity_value) if isinstance(extracted, dict) else severity_value,
        'created_at': extracted.get('created_at', created_at) if isinstance(extracted, dict) else created_at,
    }

    return {
        'status_code': 201,
        'run_event': run_event,
        'id': run_event.get('id'),
        'task_id': task_id,
        'type': type_value,
        'content': content,
        'severity': severity_value,
        'created_at': run_event.get('created_at', created_at),
    }
