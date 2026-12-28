import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['create_task']}]

ROUTES = [
    {'action': 'create_task', 'route_id': 'task_create_ops.create_task'},
]

RULES = {
    'create_task': {
        'validation': 'inputs must be dict; title must be string, trimmed non-empty and <=500 chars after trim, store trimmed; description missing/None -> empty string else must be string <=100000 chars, store as-is; status missing/None or empty-after-strip -> backlog else must be string normalized strip+lowercase in {backlog,queued,in_progress,blocked,done,cancelled} else invalid status; priority missing/None or empty-after-strip -> medium else must be string normalized strip+lowercase in {low,medium,high,urgent} else invalid priority; tags missing/None -> [] else must be list max 20 items, every item string trimmed length 1..50, store trimmed preserving order; due_at missing/None or empty-after-strip -> None else must be string, strip, parseable ISO8601 via datetime.fromisoformat after replacing trailing Z with +00:00, store trimmed original; created_at if non-empty string after strip use trimmed else server-generated datetime.now(timezone.utc).isoformat(); all validation failures return {status_code:400,error:<non-empty string>} and must not call db',
        'defaults': "description missing/None -> ''; status missing/None or empty-after-strip -> 'backlog'; priority missing/None or empty-after-strip -> 'medium'; tags missing/None -> []; due_at missing/None or empty-after-strip -> None; created_at missing/None/empty/non-string -> datetime.now(timezone.utc).isoformat()",
        'serialization': 'tags serialized with json.dumps(tags) -> tags_json ([] when omitted/None/empty); call db/tasks create_task with exactly title,created_at,status,priority,description,due_at,tags_json (no updated_at); success return 201 with task built from db result, tags parsed from tags/tags_json JSON string via json.loads fallback [] or list as-is, description defaults to empty string if None/missing, updated_at falls back to local created_at',
    }
}

_VALID_STATUSES = {'backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'}
_VALID_PRIORITIES = {'low', 'medium', 'high', 'urgent'}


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

    title_raw = inputs.get('title')
    if not isinstance(title_raw, str):
        return _error('title must be a string')
    title = title_raw.strip()
    if not title or len(title) > 500:
        return _error('title must be non-empty and <=500 chars after trim')

    description_raw = inputs.get('description')
    if description_raw is None:
        description = ''
    else:
        if not isinstance(description_raw, str):
            return _error('description must be a string')
        if len(description_raw) > 100000:
            return _error('description must be <=100000 chars')
        description = description_raw

    status_raw = inputs.get('status')
    if status_raw is None:
        status = 'backlog'
    else:
        if not isinstance(status_raw, str):
            return _error('status must be a string')
        status = status_raw.strip().lower()
        if not status:
            status = 'backlog'
        elif status not in _VALID_STATUSES:
            return _error('invalid status')

    priority_raw = inputs.get('priority')
    if priority_raw is None:
        priority = 'medium'
    else:
        if not isinstance(priority_raw, str):
            return _error('priority must be a string')
        priority = priority_raw.strip().lower()
        if not priority:
            priority = 'medium'
        elif priority not in _VALID_PRIORITIES:
            return _error('invalid priority')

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

    due_raw = inputs.get('due_at')
    if due_raw is None:
        due_at = None
    else:
        if not isinstance(due_raw, str):
            return _error('due_at must be a string')
        due_at = due_raw.strip()
        if not due_at:
            due_at = None
        else:
            parse_str = due_at
            if parse_str.endswith('Z'):
                parse_str = parse_str[:-1] + '+00:00'
            try:
                datetime.fromisoformat(parse_str)
            except Exception:
                return _error('due_at must be ISO8601')

    created_raw = inputs.get('created_at')
    if isinstance(created_raw, str) and created_raw.strip():
        created_at = created_raw.strip()
    else:
        created_at = datetime.now(timezone.utc).isoformat()

    try:
        result = transport['call_db']('db/tasks', 'create_task', {'title': title, 'created_at': created_at, 'status': status, 'priority': priority, 'description': description, 'due_at': due_at, 'tags_json': json.dumps(tags)})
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

    task_description = '' if src.get('description') is None else src.get('description')
    task = {
        'id': src.get('id'),
        'title': src.get('title') or title,
        'description': task_description,
        'due_at': src.get('due_at') if 'due_at' in src else due_at,
        'priority': src.get('priority') or priority,
        'status': src.get('status') or status,
        'tags': parsed_tags,
        'created_at': src.get('created_at') or created_at,
        'updated_at': src.get('updated_at') if src.get('updated_at') is not None else created_at,
    }
    return {'status_code': 201, 'task': task}
