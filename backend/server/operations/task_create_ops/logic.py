import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['count_tasks', 'create_task']}]

ROUTES = [
    {'action': 'create_task', 'route_id': 'task_create_ops.create_task'},
]

RULES = {
    'create_task': {
        'validation': 'inputs must be dict; title must be string, trimmed non-empty and <=500 chars after trim, store trimmed; description if present/not None must be string <=100000 chars else store as-is; status if present/not None must be string normalized strip+lowercase in {backlog,todo,pending,in_progress,done,completed,blocked,cancelled}; priority if present/not None must be string normalized strip+lowercase in {low,medium,high,urgent,critical}; tags if present/not None must be list max 20 items, every item string trimmed length 1..50, store trimmed preserving order; due_at if present/not None must be string parseable as ISO8601 (accept trailing Z by replacing with +00:00 for datetime.fromisoformat, accept date or datetime with offset), store original trimmed string; all validation failures return {status_code:400,error:<non-empty string>} and must not call db',
        'limit': 'call db/tasks count_tasks with {} first; if count>=5000 return {status_code:400,error:limit exceeded} exactly; if count result contains error return 400 with str(error)',
        'defaults': "description missing/None -> ''; status missing/None -> 'backlog'; priority missing/None -> 'medium'; tags missing/None -> []; due_at missing/None -> None",
        'serialization': 'tags serialized with json.dumps(tags) -> tags_json; created_at=updated_at=datetime.now(timezone.utc).isoformat() same value; call db/tasks create_task with title,description,status,priority,tags_json,due_at,created_at,updated_at; success return 201 with task built from db result, tags parsed from tags/tags_json JSON string via json.loads fallback [] or list as-is, description defaults to empty string if None/missing',
    }
}

_VALID_STATUSES = {'backlog', 'todo', 'pending', 'in_progress', 'done', 'completed', 'blocked', 'cancelled'}
_VALID_PRIORITIES = {'low', 'medium', 'high', 'urgent', 'critical'}


def _error(message):
    return {'status_code': 400, 'error': str(message) if str(message) else 'invalid request'}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return _error('inputs must be a dict')
    action = None
    try:
        if isinstance(transport, dict):
            action = transport.get('action')
    except Exception:
        action = None
    if not action:
        action = inputs.get('action')
    if action != 'create_task':
        return {'status_code': 400, 'error': 'unknown action'}

    # title
    title_raw = inputs.get('title')
    if not isinstance(title_raw, str):
        return _error('title must be a string')
    title = title_raw.strip()
    if not title or len(title) > 500:
        return _error('title must be non-empty and <=500 chars after trim')

    # description
    description_raw = inputs.get('description')
    if description_raw is None:
        description = ''
    else:
        if not isinstance(description_raw, str):
            return _error('description must be a string')
        if len(description_raw) > 100000:
            return _error('description must be <=100000 chars')
        description = description_raw

    # status
    status_raw = inputs.get('status')
    if status_raw is None:
        status = 'backlog'
    else:
        if not isinstance(status_raw, str):
            return _error('status must be a string')
        status = status_raw.strip().lower()
        if status not in _VALID_STATUSES:
            return _error('invalid status')

    # priority
    priority_raw = inputs.get('priority')
    if priority_raw is None:
        priority = 'medium'
    else:
        if not isinstance(priority_raw, str):
            return _error('priority must be a string')
        priority = priority_raw.strip().lower()
        if priority not in _VALID_PRIORITIES:
            return _error('invalid priority')

    # tags
    tags_raw = inputs.get('tags')
    if tags_raw is None:
        tags = []
    else:
        if not isinstance(tags_raw, list):
            return _error('tags must be a list')
        if len(tags_raw) > 20:
            return _error('tags must have at most 20 items')
        tags = []
        for item in tags_raw:
            if not isinstance(item, str):
                return _error('each tag must be a string')
            trimmed = item.strip()
            if len(trimmed) < 1 or len(trimmed) > 50:
                return _error('each tag trimmed length must be 1..50')
            tags.append(trimmed)

    # due_at
    due_raw = inputs.get('due_at')
    if due_raw is None:
        due_at = None
    else:
        if not isinstance(due_raw, str):
            return _error('due_at must be a string')
        due_at = due_raw.strip()
        parse_str = due_at
        if parse_str.endswith('Z'):
            parse_str = parse_str[:-1] + '+00:00'
        try:
            datetime.fromisoformat(parse_str)
        except Exception:
            return _error('due_at must be ISO8601')

    # business flow
    try:
        count_result = transport['call_db']('db/tasks', 'count_tasks', {})
    except Exception as exc:
        return _error(str(exc) or 'count_tasks failed')
    if isinstance(count_result, dict) and 'error' in count_result:
        return {'status_code': 400, 'error': str(count_result['error'])}
    try:
        count = int(count_result.get('count', 0)) if isinstance(count_result, dict) else 0
    except Exception:
        count = 0
    if count >= 5000:
        return {'status_code': 400, 'error': 'limit exceeded'}

    tags_json = json.dumps(tags)
    now = datetime.now(timezone.utc).isoformat()
    created_at = now
    updated_at = now

    try:
        result = transport['call_db']('db/tasks', 'create_task', {
            'title': title,
            'description': description,
            'status': status,
            'priority': priority,
            'tags_json': tags_json,
            'due_at': due_at,
            'created_at': created_at,
            'updated_at': updated_at,
        })
    except Exception as exc:
        return _error(str(exc) or 'create_task failed')

    if isinstance(result, dict) and 'error' in result:
        return {'status_code': 400, 'error': str(result['error'])}

    if isinstance(result, dict) and isinstance(result.get('task'), dict):
        src = result['task']
    elif isinstance(result, dict):
        src = result
    else:
        src = {}

    # tags parsing
    if 'tags' in src and src.get('tags') is not None:
        candidate = src.get('tags')
    elif 'tags_json' in src:
        candidate = src.get('tags_json')
    else:
        candidate = None
    if isinstance(candidate, str):
        try:
            parsed = json.loads(candidate)
            parsed_tags = parsed if isinstance(parsed, list) else []
        except Exception:
            parsed_tags = []
    elif isinstance(candidate, list):
        parsed_tags = candidate
    else:
        parsed_tags = []

    # description defaults to '' if None/missing
    if src.get('description') is None:
        task_description = ''
    else:
        task_description = src.get('description')

    task = {
        'id': src.get('id') if 'id' in src else None,
        'title': src.get('title') if src.get('title') is not None else title,
        'description': task_description,
        'due_at': src.get('due_at') if 'due_at' in src else due_at,
        'priority': src.get('priority') if src.get('priority') is not None else priority,
        'status': src.get('status') if src.get('status') is not None else status,
        'tags': parsed_tags,
        'created_at': src.get('created_at') if src.get('created_at') is not None else created_at,
        'updated_at': src.get('updated_at') if src.get('updated_at') is not None else updated_at,
    }
    # due_at fallback handling: if key present but None, keep None (already); if missing use validated
    # title/status/priority already handled above
    return {'status_code': 201, 'task': task}
