import json

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['search_tasks']}, {'target': 'db/notes', 'actions': ['search_notes']}, {'target': 'db/artifacts', 'actions': ['search_artifacts']}]
ROUTES = {'search': 'search_ops.search'}
RULES = {'search': {'auth': 'passcode', 'inputs': {'q': 'string', 'limit': 'int?'}, 'outputs': {'status_code': 'int', 'tasks': 'list?', 'notes': 'list?', 'artifacts': 'list?', 'error': 'string?'}}}


def _parse_tags_value(value):
    if isinstance(value, list):
        return list(value)
    if isinstance(value, str):
        if not value.strip():
            return []
        try:
            parsed = json.loads(value)
        except Exception:
            return []
        if isinstance(parsed, list):
            return parsed
        return []
    return []


def _extract_tags(item):
    if 'tags' in item:
        v = item.get('tags')
        if isinstance(v, list):
            return list(v)
        if isinstance(v, str):
            return _parse_tags_value(v)
    if 'tags_json' in item:
        return _parse_tags_value(item.get('tags_json'))
    if 'tags' in item:
        return _parse_tags_value(item.get('tags'))
    return []


def _transform_tasks(items):
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        copied = dict(item)
        tags = _extract_tags(copied)
        copied.pop('tags_json', None)
        copied['tags'] = tags
        out.append(copied)
    return out[:50]


def _transform_notes(items):
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        copied = dict(item)
        tags = _extract_tags(copied)
        copied.pop('tags_json', None)
        copied['tags'] = tags
        pinned_val = copied.get('pinned')
        if isinstance(pinned_val, bool):
            pinned = pinned_val
        elif 'pinned_int' in copied:
            pinned = bool(copied.get('pinned_int'))
        elif isinstance(pinned_val, int):
            pinned = bool(pinned_val)
        else:
            pinned = False
        copied.pop('pinned_int', None)
        copied['pinned'] = pinned
        out.append(copied)
    return out[:50]


def _transform_artifacts(items):
    out = []
    for item in items:
        if not isinstance(item, dict):
            continue
        copied = dict(item)
        copied.pop('text_content', None)
        out.append(copied)
    return out[:50]


def _get_items(result):
    if not isinstance(result, dict):
        return []
    items = result.get('items')
    if not isinstance(items, list):
        return []
    return items


def _call_db(transport, service, action, args):
    try:
        call_db = transport.get('call_db') if isinstance(transport, dict) else None
        if not callable(call_db):
            return []
        result = call_db(service, action, args)
        return _get_items(result)
    except Exception:
        return []


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = inputs.get('action')
    if action is None:
        action = transport.get('action')
    if action not in (None, 'search'):
        return {'status_code': 400, 'error': 'unknown action'}
    q_raw = inputs.get('q')
    if not isinstance(q_raw, str) or not q_raw.strip() or len(q_raw) > 500:
        return {'status_code': 400, 'error': 'q is required and must be a non-empty string of at most 500 characters'}
    q = q_raw.strip()
    limit_raw = inputs.get('limit', 50)
    if isinstance(limit_raw, bool) or not isinstance(limit_raw, int) or limit_raw < 1:
        return {'status_code': 400, 'error': 'limit must be a positive integer'}
    limit = min(limit_raw, 50)
    tasks_items = _call_db(transport, 'db/tasks', 'search_tasks', {'limit': limit, 'q': q})
    notes_items = _call_db(transport, 'db/notes', 'search_notes', {'limit': limit, 'q': q})
    artifacts_items = _call_db(transport, 'db/artifacts', 'search_artifacts', {'limit': limit, 'q': q})
    return {'status_code': 200, 'tasks': _transform_tasks(tasks_items), 'notes': _transform_notes(notes_items), 'artifacts': _transform_artifacts(artifacts_items)}
