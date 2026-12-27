from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['get_task']}, {'target': 'db/artifacts', 'actions': ['count_artifacts', 'create_artifact']}]
ROUTES = [{'route_id': 'artifact_create_ops.create_artifact', 'method': 'POST', 'path': '/api/artifacts', 'action': 'create_artifact', 'auth': 'passcode', 'inputs': {'task_id': 'int?', 'name': 'string', 'media_type': 'string?', 'text_content': 'string'}}]
RULES = {'create_artifact': {'auth': 'passcode', 'inputs': {'task_id': 'int?', 'name': 'string', 'media_type': 'string?', 'text_content': 'string'}, 'name_max': 500, 'media_type_max': 200, 'media_type_default': 'text/plain', 'max_bytes': 1048576, 'max_artifacts': 2000}}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    if action is None or action == '':
        action = 'create_artifact'
    if action != 'create_artifact':
        return {'status_code': 400, 'error': 'unknown action'}

    # 1. name
    name = inputs.get('name')
    if not isinstance(name, str):
        return {'status_code': 400, 'error': 'invalid name'}
    trimmed_name = name.strip()
    if not trimmed_name or len(trimmed_name) > 500:
        return {'status_code': 400, 'error': 'invalid name'}

    # 2. text_content
    if 'text_content' not in inputs or not isinstance(inputs.get('text_content'), str):
        return {'status_code': 400, 'error': 'invalid text_content'}
    text_content = inputs.get('text_content')

    # 3. media_type
    media_type_raw = inputs.get('media_type')
    if media_type_raw is None:
        media_type = 'text/plain'
    elif not isinstance(media_type_raw, str):
        return {'status_code': 400, 'error': 'invalid media_type'}
    else:
        trimmed_media = media_type_raw.strip()
        if not trimmed_media:
            media_type = 'text/plain'
        elif len(trimmed_media) > 200:
            return {'status_code': 400, 'error': 'invalid media_type'}
        else:
            media_type = trimmed_media

    # 4. task_id
    task_id = inputs.get('task_id')
    if task_id is None:
        task_id = None
    elif isinstance(task_id, bool) or not isinstance(task_id, int):
        return {'status_code': 400, 'error': 'invalid task_id'}

    # 5. size_bytes
    size_bytes = len(text_content.encode('utf-8'))
    if size_bytes > 1048576:
        return {'status_code': 413, 'error': 'artifact too large'}

    call_db = transport.get('call_db')

    # Verify task if provided
    if task_id is not None:
        result = call_db('db/tasks', 'get_task', {'id': task_id}) if callable(call_db) else None
        if isinstance(result, (tuple, list)):
            result = result[0] if result else None
        if not isinstance(result, dict) or not result or result.get('error'):
            return {'status_code': 400, 'error': 'unknown task_id'}
        _sc = result.get('status_code')
        if isinstance(_sc, (int, float)) and not isinstance(_sc, bool) and _sc >= 400:
            return {'status_code': 400, 'error': 'unknown task_id'}
        if isinstance(result.get('task'), dict):
            task = result.get('task')
        elif 'task' in result:
            return {'status_code': 400, 'error': 'unknown task_id'}
        else:
            task = result
        if not isinstance(task, dict) or task.get('id') is None:
            return {'status_code': 400, 'error': 'unknown task_id'}

    # Count limit
    count_result = call_db('db/artifacts', 'count_artifacts', {}) if callable(call_db) else {}
    _raw_count = count_result.get('count', 0) if isinstance(count_result, dict) else 0
    count_val = _raw_count if isinstance(_raw_count, int) and not isinstance(_raw_count, bool) else 0
    if count_val >= 2000:
        return {'status_code': 400, 'error': 'artifact limit reached'}

    created_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

    create_result = call_db('db/artifacts', 'create_artifact', {'created_at': created_at, 'media_type': media_type, 'name': trimmed_name, 'size_bytes': size_bytes, 'task_id': task_id, 'text_content': text_content}) if callable(call_db) else {}
    if isinstance(create_result, (tuple, list)):
        create_result = create_result[0] if create_result else {}
    if isinstance(create_result, dict):
        artifact = create_result.get('artifact', create_result)
    else:
        artifact = {}
    if not isinstance(artifact, dict):
        artifact = {}

    return {'status_code': 201, 'id': artifact.get('id'), 'task_id': artifact.get('task_id', task_id), 'name': artifact.get('name', trimmed_name), 'media_type': artifact.get('media_type', media_type), 'size_bytes': artifact.get('size_bytes', size_bytes), 'created_at': artifact.get('created_at', created_at), 'text_content': text_content, 'artifact': {**artifact, 'text_content': text_content}}
