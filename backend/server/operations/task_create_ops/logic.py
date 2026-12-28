import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['create_task']}]

ROUTES = [
    {'action': 'create_task', 'route_id': 'task_create_ops.create_task'},
]

RULES = {
    'create_task': {
        'validation': 'inputs must be dict; title missing/None/not-string/empty-after-strip returns 422 title is required, trimmed length >500 returns 422 title must be non-empty and <=500 chars after trim, store trimmed; description if present/not-None must be string <=100000 chars, store as-is; status if present/not-None and non-empty-after-strip must be string normalized strip+lowercase in {backlog,queued,in_progress,blocked,done,cancelled} else invalid status; priority if present/not-None and non-empty-after-strip must be string normalized strip+lowercase in {low,medium,high,urgent} else invalid priority; due_at if present/not-None and non-empty-after-strip must be string, strip, parseable ISO8601 via datetime.fromisoformat after replacing trailing Z with +00:00, store trimmed original; tags is canonical public list input: if present/not-None must be list max20, each string trimmed length1..50, serialize json.dumps(trimmed list) to tags_json, if missing/None tags_json is []; ignore client created_at/updated_at; all validation failures return {status_code:422,error:<non-empty string>} and must not call db',
        'defaults': 'no defaults injected into db payload for absent optionals except tags_json always included as json.dumps(tags) or [] when absent; return fallbacks: description empty string if src None/missing, due_at validated or None, priority validated or medium, status validated or backlog, created_at/updated_at now',
        'serialization': 'single now=datetime.now(timezone.utc).isoformat() after validation; call db/tasks create_task with exactly title,created_at=now,updated_at=now (same value) plus optional fields only if present (description as-is if non-empty-after-strip, status normalized, priority normalized, due_at trimmed) and always tags_json; no client created_at; success return 201 with task built from db result, tags parsed from tags/tags_json JSON string via json.loads fallback [] or list as-is; DB exception/error-result branches return 400',
    }
}

_VALID_STATUSES = {'backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'}
_VALID_PRIORITIES = {'low', 'medium', 'high', 'urgent'}


def _error(message):
    return (422, {'status_code': 422, 'error': str(message) if str(message) else 'invalid request'})


def _title_required_error():
    return (422, {'task': None, 'error': 'title is required', 'status_code': 422})


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return (422, {'task': None, 'error': 'title is required', 'status_code': 422})
    action = None
    try:
        if isinstance(transport, dict):
            action = transport.get('action')
    except Exception:
        action = None
    if not action:
        action = inputs.get('action')
    if action != 'create_task':
        return (400, {'status_code': 400, 'error': 'unknown action'})
    raw_title = inputs.get('title') if isinstance(inputs, dict) else None
    if raw_title is None or not isinstance(raw_title, str) or raw_title.strip() == '':
        return (422, {'task': None, 'error': 'title is required', 'status_code': 422})
    title = raw_title.strip()
    if len(title) > 500:
        return _error('title must be non-empty and <=500 chars after trim')
    description = None
    if 'description' in inputs and inputs.get('description') is not None:
        description_raw = inputs.get('description')
        if not isinstance(description_raw, str):
            return _error('description must be a string')
        if len(description_raw) > 100000:
            return _error('description must be <=100000 chars')
        description = description_raw
    status = None
    if 'status' in inputs and inputs.get('status') is not None:
        status_raw = inputs.get('status')
        if not isinstance(status_raw, str):
            return _error('status must be a string')
        normalized = status_raw.strip().lower()
        if normalized:
            if normalized not in _VALID_STATUSES:
                return _error('invalid status')
            status = normalized
    priority = None
    if 'priority' in inputs and inputs.get('priority') is not None:
        priority_raw = inputs.get('priority')
        if not isinstance(priority_raw, str):
            return _error('priority must be a string')
        normalized = priority_raw.strip().lower()
        if normalized:
            if normalized not in _VALID_PRIORITIES:
                return _error('invalid priority')
            priority = normalized
    tags_json = json.dumps([])
    if 'tags' in inputs and inputs.get('tags') is not None:
        tags_raw = inputs.get('tags')
        if not isinstance(tags_raw, list):
            return _error('tags must be a list')
        if len(tags_raw) > 20:
            return _error('tags must have at most 20 items')
        trimmed_tags = []
        for item in tags_raw:
            if not isinstance(item, str):
                return _error('each tag must be a string')
            trimmed = item.strip()
            if len(trimmed) < 1 or len(trimmed) > 50:
                return _error('each tag trimmed length must be 1..50')
            trimmed_tags.append(trimmed)
        tags_json = json.dumps(trimmed_tags, ensure_ascii=False)
    due_at = None
    if 'due_at' in inputs and inputs.get('due_at') is not None:
        due_raw = inputs.get('due_at')
        if not isinstance(due_raw, str):
            return _error('due_at must be a string')
        trimmed_due = due_raw.strip()
        if trimmed_due:
            parse_str = trimmed_due
            if parse_str.endswith('Z'):
                parse_str = parse_str[:-1] + '+00:00'
            try:
                datetime.fromisoformat(parse_str)
            except Exception:
                return _error('due_at must be ISO8601')
            due_at = trimmed_due
    now = datetime.now(timezone.utc).isoformat()
    payload = {'title': title, 'created_at': now, 'updated_at': now}
    if description is not None and description.strip():
        payload['description'] = description
    if status is not None:
        payload['status'] = status
    if priority is not None:
        payload['priority'] = priority
    if due_at is not None:
        payload['due_at'] = due_at
    payload['tags_json'] = tags_json
    try:
        result = transport['call_db']('db/tasks', 'create_task', payload)
    except Exception as exc:
        return (400, {'status_code': 400, 'error': str(exc) or 'create_task failed'})
    if isinstance(result, dict) and 'error' in result:
        return (400, {'status_code': 400, 'error': str(result['error'])})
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
    task = {
        'id': src.get('id'),
        'title': src.get('title') or title,
        'description': '' if src.get('description') is None else src.get('description'),
        'due_at': src.get('due_at') if 'due_at' in src else due_at,
        'priority': src.get('priority') or priority or 'medium',
        'status': src.get('status') or status or 'backlog',
        'tags': parsed_tags,
        'created_at': src.get('created_at') or now,
        'updated_at': src.get('updated_at') if src.get('updated_at') is not None else now,
    }
    return (201, {'status_code': 201, 'task': task})
