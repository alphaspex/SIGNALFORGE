ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/artifacts', 'actions': ['get_artifact', 'delete_artifact']}]

ROUTES = {
    'get_artifact': {'inputs': {'id': 'int'}},
    'delete_artifact': {'inputs': {'id': 'int'}},
}

RULES = {
    'get_artifact': 'id required int>0 else 400, missing artifact 404',
    'delete_artifact': 'id required int>0 else 400, missing artifact 404',
}


def _validate_id(inputs):
    if not isinstance(inputs, dict):
        return None
    value = inputs.get('id')
    if isinstance(value, bool):
        return None
    if not isinstance(value, int):
        return None
    if value <= 0:
        return None
    return value


def _error(status_code, message):
    return {'status_code': status_code, 'error': message}


def _get_artifact(transport, artifact_id):
    return transport['call_db']('db/artifacts', 'get_artifact', {'id': artifact_id})


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = inputs.get('action')
    if not action and isinstance(transport, dict):
        action = transport.get('action')

    if action == 'get_artifact':
        artifact_id = _validate_id(inputs)
        if artifact_id is None:
            return _error(400, 'id must be a positive integer')
        try:
            result = _get_artifact(transport, artifact_id)
        except Exception as exc:
            return _error(500, str(exc))
        if not result or not isinstance(result, dict) or result.get('artifact') is None:
            return _error(404, 'artifact not found')
        artifact = result.get('artifact')
        if not isinstance(artifact, dict):
            return _error(404, 'artifact not found')
        return {
            'status_code': 200,
            'id': artifact.get('id'),
            'task_id': artifact.get('task_id'),
            'name': artifact.get('name'),
            'media_type': artifact.get('media_type'),
            'size_bytes': artifact.get('size_bytes'),
            'text_content': artifact.get('text_content'),
            'created_at': artifact.get('created_at'),
        }

    if action == 'delete_artifact':
        artifact_id = _validate_id(inputs)
        if artifact_id is None:
            return _error(400, 'id must be a positive integer')
        try:
            result = _get_artifact(transport, artifact_id)
        except Exception as exc:
            return _error(500, str(exc))
        if not result or not isinstance(result, dict) or result.get('artifact') is None:
            return _error(404, 'artifact not found')
        try:
            delete_result = transport['call_db']('db/artifacts', 'delete_artifact', {'id': artifact_id})
        except Exception as exc:
            return _error(500, str(exc))
        if not isinstance(delete_result, dict) or delete_result.get('deleted') is not True:
            return _error(404, 'artifact not found')
        return {'status_code': 200, 'deleted': True, 'id': artifact_id}

    return _error(400, 'unknown action')
