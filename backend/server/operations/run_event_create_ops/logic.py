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


def _error(status_code, message, inputs=None, created_at=None):
    if not isinstance(inputs, dict):
        inputs = {}
    _tid = inputs.get('task_id')
    _task_id = _tid if type(_tid) is int and _tid > 0 else 0
    _type_raw = inputs.get('type')
    _type = _type_raw.strip() if isinstance(_type_raw, str) else ''
    _content_raw = inputs.get('content')
    _content = _content_raw if isinstance(_content_raw, str) else ''
    _sev_raw = inputs.get('severity')
    if isinstance(_sev_raw, str) and _sev_raw.strip().lower() in _SEVERITIES:
        _severity = _sev_raw.strip().lower()
    else:
        _severity = 'info'
    if not isinstance(created_at, str) or not created_at:
        created_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    return {
        'status_code': status_code,
        'error': message,
        'task_id': _task_id,
        'type': _type,
        'content': _content,
        'severity': _severity,
        'created_at': created_at,
    }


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
    created_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    if not isinstance(inputs, dict):
        return _error(400, 'inputs must be a dict', inputs, created_at)
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if action != 'create_run_event':
        return _error(400, 'unknown action', inputs, created_at)

    # Validation BEFORE any DB call
    if 'task_id' not in inputs or inputs.get('task_id') is None:
        return _error(400, 'task_id is required', inputs, created_at)
    task_id = inputs.get('task_id')
    if type(task_id) is not int:
        return _error(400, 'task_id must be an int', inputs, created_at)
    if task_id <= 0:
        return _error(400, 'task_id must be > 0', inputs, created_at)

    if 'type' not in inputs or inputs.get('type') is None:
        return _error(400, 'type is required', inputs, created_at)
    type_raw = inputs.get('type')
    if not isinstance(type_raw, str):
        return _error(400, 'type must be a string', inputs, created_at)
    type_value = type_raw.strip()
    if not type_value:
        return _error(400, 'type must be a non-empty string', inputs, created_at)

    if 'content' not in inputs or inputs.get('content') is None:
        return _error(400, 'content is required', inputs, created_at)
    content = inputs.get('content')
    if not isinstance(content, str):
        return _error(400, 'content must be a string', inputs, created_at)
    if not content.strip():
        return _error(400, 'content must be a non-empty string', inputs, created_at)
    if len(content) > 100000:
        return _error(400, 'content must be at most 100000 characters', inputs, created_at)

    severity_raw = inputs.get('severity', None)
    if severity_raw is None:
        severity_value = 'info'
    elif isinstance(severity_raw, str) and severity_raw.strip() == '':
        severity_value = 'info'
    elif not isinstance(severity_raw, str):
        return _error(400, 'severity must be a string', inputs, created_at)
    else:
        severity_value = severity_raw.strip().lower()
        if not severity_value:
            severity_value = 'info'
        elif severity_value not in _SEVERITIES:
            return _error(400, 'severity must be one of info, warning, error', inputs, created_at)

    try:
        call_db = transport['call_db']

        # 1) Verify task exists
        task_result = call_db('db/tasks', 'get_task', {'id': task_id})
        task = _extract_task(task_result)
        if task is None:
            return _error(404, 'task not found', inputs, created_at)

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
            return _error(400, 'run event limit reached', inputs, created_at)

        # 3) Create run event
        create_result = call_db('db/run_events', 'create_run_event', {
            'task_id': task_id,
            'type': type_value,
            'content': content,
            'severity': severity_value,
            'created_at': created_at,
        })
    except Exception as e:
        return _error(400, str(e), inputs, created_at)

    extracted = {}
    if isinstance(create_result, dict):
        candidate = create_result.get('run_event')
        if isinstance(candidate, dict):
            extracted = candidate
        elif 'id' in create_result:
            extracted = create_result
        else:
            extracted = {}

    return {
        'id': extracted.get('id') if isinstance(extracted, dict) else None,
        'task_id': extracted.get('task_id') or task_id,
        'type': extracted.get('type') or type_value,
        'content': extracted.get('content') or content,
        'severity': extracted.get('severity') or severity_value,
        'created_at': extracted.get('created_at') or created_at,
        'run_event': extracted,
        'status_code': 201,
    }
