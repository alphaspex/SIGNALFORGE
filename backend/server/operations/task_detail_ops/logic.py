import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = ['db/tasks:get_task', 'db/tasks:update_task', 'db/run_events:list_run_events', 'db/artifacts:list_artifacts']
ROUTES = {
    'get_task': {'method': 'GET', 'path': '/api/tasks/{id}', 'action': 'get_task'},
    'update_task': {'method': 'PUT', 'path': '/api/tasks/{id}', 'action': 'update_task'},
}
RULES = {
    'get_task': {
        'id': 'must be a positive integer',
        'not_found': "get_task ALWAYS returns exactly {counts:dict, status_code:int, task:dict} with NO 'error' key, e.g. {'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}} (no error key)",
    },
    'update_task': {
        'id': 'must be a positive integer',
        'title': 'if present must be a non-empty string (stripped)',
        'description': 'if present must be a string (empty allowed)',
        'status': "if present and non-empty must be one of {'backlog','queued','in_progress','blocked','done','cancelled'}; '', None, or omitted = no-change",
        'priority': "if present and non-empty must be one of {'low','medium','high','urgent'}; '', None, or omitted = no-change",
        'tags': 'if present must be a list of non-empty strings, deduped preserving order',
        'tags_json': 'if present and tags absent must be JSON list of non-empty strings',
        'due_at': 'if present may be None or a non-empty string',
        'not_found': "{'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}} with NO 'error' key",
    },
    'unknown_action': "{'status_code': 400, 'error': 'unknown action'}",
}

_VALID_STATUS = {'backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'}
_VALID_PRIORITY = {'low', 'medium', 'high', 'urgent'}


def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _call_db(transport, service_key, action, args):
    if transport and callable(transport.get('call_db')):
        return transport['call_db'](service_key, action, args)
    if transport and callable(transport.get('call_service')):
        return transport['call_service'](service_key, action, args)
    raise RuntimeError('no db transport available')


def _unwrap_task(result):
    if isinstance(result, dict) and isinstance(result.get('task'), dict):
        return result['task']
    return result


def _parse_tags(task_dict):
    if not isinstance(task_dict, dict):
        return {}
    task = dict(task_dict)
    tags_json = task.pop('tags_json', None)
    tags_value = task.get('tags')
    tags_list = []
    if isinstance(tags_value, list):
        tags_list = list(tags_value)
    elif isinstance(tags_json, str) and tags_json.strip() != '':
        try:
            parsed = json.loads(tags_json)
            if isinstance(parsed, list):
                tags_list = parsed
            else:
                tags_list = _tags_from_string(tags_value) if isinstance(tags_value, str) else []
        except Exception:
            tags_list = _tags_from_string(tags_value) if isinstance(tags_value, str) else []
    elif isinstance(tags_value, str):
        tags_list = _tags_from_string(tags_value)
    elif tags_value is None:
        tags_list = []
    else:
        tags_list = []
    task['tags'] = tags_list
    return task


def _tags_from_string(value):
    if not isinstance(value, str) or value == '':
        return []
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return parsed
    except Exception:
        pass
    return [part.strip() for part in value.split(',') if part.strip()]


def _validate_id(inputs):
    if not isinstance(inputs, dict) or 'id' not in inputs:
        return None, {'status_code': 400, 'error': 'id must be a positive integer'}
    raw = inputs.get('id')
    if isinstance(raw, bool):
        return None, {'status_code': 400, 'error': 'id must be a positive integer'}
    if isinstance(raw, str):
        stripped = raw.strip()
        try:
            raw = int(stripped)
        except Exception:
            return None, {'status_code': 400, 'error': 'id must be a positive integer'}
    if not isinstance(raw, int) or raw <= 0:
        return None, {'status_code': 400, 'error': 'id must be a positive integer'}
    return raw, None


def _is_missing_task(result):
    task = _unwrap_task(result)
    if not task or not isinstance(task, dict):
        return True
    if task.get('error'):
        return True
    if 'id' not in task or task.get('id') is None:
        return True
    return False


def _count_total(transport, service_key, action, task_id):
    try:
        result = _call_db(transport, service_key, action, {'page': 1, 'task_id': task_id})
        if isinstance(result, dict):
            return int(result.get('total', 0) or 0)
        return 0
    except Exception:
        return 0


def _handle_get_task(inputs, transport):
    task_id, err = _validate_id(inputs)
    if err:
        return {'status_code': 400, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}}
    try:
        result = _call_db(transport, 'db/tasks', 'get_task', {'id': task_id})
    except Exception:
        return {'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}}
    if _is_missing_task(result):
        return {'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}}
    task = _parse_tags(_unwrap_task(result))
    run_events_total = _count_total(transport, 'db/run_events', 'list_run_events', task_id)
    artifacts_total = _count_total(transport, 'db/artifacts', 'list_artifacts', task_id)
    return {'status_code': 200, 'task': task, 'counts': {'run_events': run_events_total, 'artifacts': artifacts_total}}


def _handle_update_task(inputs, transport):
    task_id, err = _validate_id(inputs)
    if err:
        return err
    updates = {}
    if 'title' in inputs:
        value = inputs.get('title')
        if not isinstance(value, str) or value.strip() == '':
            return {'status_code': 400, 'error': 'title must be a non-empty string'}
        updates['title'] = value.strip()
    if 'description' in inputs:
        value = inputs.get('description')
        if not isinstance(value, str):
            return {'status_code': 400, 'error': 'description must be a string'}
        updates['description'] = value
    if 'status' in inputs:
        value = inputs.get('status')
        if value is None or value == '':
            pass
        elif not isinstance(value, str) or value not in _VALID_STATUS:
            return {'status_code': 400, 'error': 'invalid status'}
        else:
            updates['status'] = value
    if 'priority' in inputs:
        value = inputs.get('priority')
        if value is None or value == '':
            pass
        elif not isinstance(value, str) or value not in _VALID_PRIORITY:
            return {'status_code': 400, 'error': 'invalid priority'}
        else:
            updates['priority'] = value
    if 'tags' in inputs:
        value = inputs.get('tags')
        if not isinstance(value, list):
            return {'status_code': 400, 'error': 'tags must be a list of strings'}
        cleaned = []
        seen = set()
        for item in value:
            if not isinstance(item, str) or item.strip() == '':
                return {'status_code': 400, 'error': 'tags must be a list of strings'}
            stripped = item.strip()
            if stripped not in seen:
                seen.add(stripped)
                cleaned.append(stripped)
        updates['tags_json'] = json.dumps(cleaned)
        updates['_tags_list'] = cleaned
    elif 'tags_json' in inputs:
        raw_tags = inputs.get('tags_json')
        if isinstance(raw_tags, list):
            value = raw_tags
        elif isinstance(raw_tags, str):
            try:
                value = json.loads(raw_tags)
            except Exception:
                return {'status_code': 400, 'error': 'tags must be a list of strings'}
            if not isinstance(value, list):
                return {'status_code': 400, 'error': 'tags must be a list of strings'}
        else:
            return {'status_code': 400, 'error': 'tags must be a list of strings'}
        cleaned = []
        seen = set()
        for item in value:
            if not isinstance(item, str) or item.strip() == '':
                return {'status_code': 400, 'error': 'tags must be a list of strings'}
            stripped = item.strip()
            if stripped not in seen:
                seen.add(stripped)
                cleaned.append(stripped)
        updates['tags_json'] = json.dumps(cleaned)
        updates['_tags_list'] = cleaned
    if 'due_at' in inputs:
        value = inputs.get('due_at')
        if value is not None and (not isinstance(value, str) or value.strip() == ''):
            return {'status_code': 400, 'error': 'invalid due_at'}
        updates['due_at'] = value
    try:
        existing_result = _call_db(transport, 'db/tasks', 'get_task', {'id': task_id})
    except Exception:
        return {'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}}
    if _is_missing_task(existing_result):
        return {'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}}
    existing_task = _unwrap_task(existing_result)
    tags_list = updates.pop('_tags_list', None)
    args = {'id': task_id, 'updated_at': _now_iso()}
    args.update(updates)
    try:
        result = _call_db(transport, 'db/tasks', 'update_task', args)
    except Exception:
        return {'status_code': 404, 'task': {}, 'counts': {'run_events': 0, 'artifacts': 0}}
    if _is_missing_task(result):
        merged = dict(existing_task) if isinstance(existing_task, dict) else {}
        for key, val in updates.items():
            if key == 'tags_json':
                merged['tags'] = tags_list if tags_list is not None else val
            else:
                merged[key] = val
        return {'status_code': 200, 'task': _parse_tags(merged)}
    return {'status_code': 200, 'task': _parse_tags(_unwrap_task(result))}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = inputs.get('action')
    if not action and isinstance(transport, dict):
        action = transport.get('action')
    if action == 'get_task':
        return _handle_get_task(inputs, transport)
    if action == 'update_task':
        return _handle_update_task(inputs, transport)
    return {'status_code': 400, 'error': 'unknown action'}
