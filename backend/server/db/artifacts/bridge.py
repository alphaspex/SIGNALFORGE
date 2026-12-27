FEEDS = 'db/artifacts'
ALLOWED_CALLERS = ["operations/artifact_create_ops","operations/artifact_detail_ops","operations/artifact_list_ops","operations/dashboard_ops","operations/export_ops","operations/import_ops","operations/reset_ops","operations/search_ops","operations/task_detail_ops"]
OUTBOUND_BRIDGES = []
ROUTES = []


def _is_int(value):
    return type(value) is int


def _strip_field(inputs, field):
    if isinstance(inputs, dict) and field in inputs and isinstance(inputs[field], str):
        inputs[field] = inputs[field].strip()


def _validate_no_inputs(inputs, transport):
    if inputs is None:
        return True, ''
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    return True, ''


def validate_never_execute_content(inputs, transport):
    if isinstance(inputs, dict) and 'text_content' in inputs and inputs['text_content'] is not None:
        if not isinstance(inputs['text_content'], str):
            return False, 'text_content must be a string'
    return True, ''


def validate_ops_enforces_1mb_limit(inputs, transport):
    return True, ''


def validate_create_artifact(inputs, transport):
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    for field in ('name', 'media_type', 'created_at', 'text_content'):
        _strip_field(inputs, field)
    if 'name' not in inputs or not isinstance(inputs.get('name'), str) or not inputs['name']:
        return False, 'name is required and must be a non-empty string'
    if 'created_at' not in inputs or not isinstance(inputs.get('created_at'), str) or not inputs['created_at']:
        return False, 'created_at is required and must be a non-empty string'
    if 'task_id' in inputs and inputs['task_id'] is not None and not _is_int(inputs['task_id']):
        return False, 'task_id must be an integer or null'
    if 'media_type' in inputs and inputs['media_type'] is not None and not isinstance(inputs['media_type'], str):
        return False, 'media_type must be a string'
    if 'size_bytes' in inputs and inputs['size_bytes'] is not None:
        if not _is_int(inputs['size_bytes']) or inputs['size_bytes'] < 0:
            return False, 'size_bytes must be an integer >= 0'
    if 'text_content' in inputs and inputs['text_content'] is not None and not isinstance(inputs['text_content'], str):
        return False, 'text_content must be a string'
    inputs.setdefault('media_type', 'text/plain')
    inputs.setdefault('size_bytes', 0)
    inputs.setdefault('text_content', '')
    return True, ''


def validate_insert_with_id(inputs, transport):
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    for field in ('name', 'media_type', 'created_at', 'text_content'):
        _strip_field(inputs, field)
    if 'id' not in inputs or not _is_int(inputs.get('id')) or inputs['id'] <= 0:
        return False, 'id is required and must be an integer > 0'
    if 'name' not in inputs or not isinstance(inputs.get('name'), str) or not inputs['name']:
        return False, 'name is required and must be a non-empty string'
    if 'created_at' not in inputs or not isinstance(inputs.get('created_at'), str) or not inputs['created_at']:
        return False, 'created_at is required and must be a non-empty string'
    if 'task_id' in inputs and inputs['task_id'] is not None and not _is_int(inputs['task_id']):
        return False, 'task_id must be an integer or null'
    if 'media_type' in inputs and inputs['media_type'] is not None and not isinstance(inputs['media_type'], str):
        return False, 'media_type must be a string'
    if 'size_bytes' in inputs and inputs['size_bytes'] is not None:
        if not _is_int(inputs['size_bytes']) or inputs['size_bytes'] < 0:
            return False, 'size_bytes must be an integer >= 0'
    if 'text_content' in inputs and inputs['text_content'] is not None and not isinstance(inputs['text_content'], str):
        return False, 'text_content must be a string'
    inputs.setdefault('media_type', 'text/plain')
    inputs.setdefault('size_bytes', 0)
    inputs.setdefault('text_content', '')
    return True, ''


def validate_get_artifact(inputs, transport):
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    if 'id' not in inputs or not _is_int(inputs.get('id')) or inputs['id'] <= 0:
        return False, 'id is required and must be an integer > 0'
    return True, ''


def validate_delete_artifact(inputs, transport):
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    if 'id' not in inputs or not _is_int(inputs.get('id')) or inputs['id'] <= 0:
        return False, 'id is required and must be an integer > 0'
    return True, ''


def validate_count_artifacts(inputs, transport):
    return _validate_no_inputs(inputs, transport)


def validate_storage_bytes(inputs, transport):
    return _validate_no_inputs(inputs, transport)


def validate_list_all(inputs, transport):
    return _validate_no_inputs(inputs, transport)


def validate_clear_all(inputs, transport):
    return _validate_no_inputs(inputs, transport)


def validate_list_artifacts(inputs, transport):
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    for field in ('q', 'media_type'):
        _strip_field(inputs, field)
    if 'q' in inputs and inputs['q'] is not None and not isinstance(inputs['q'], str):
        return False, 'q must be a string'
    if 'task_id' in inputs and inputs['task_id'] is not None and not _is_int(inputs['task_id']):
        return False, 'task_id must be an integer or null'
    if 'media_type' in inputs and inputs['media_type'] is not None and not isinstance(inputs['media_type'], str):
        return False, 'media_type must be a string'
    if 'page' in inputs and inputs['page'] is not None:
        if not _is_int(inputs['page']) or inputs['page'] < 1:
            return False, 'page must be an integer >= 1'
    if 'page_size' in inputs and inputs['page_size'] is not None:
        if not _is_int(inputs['page_size']) or inputs['page_size'] <= 0:
            return False, 'page_size must be an integer > 0'
    inputs.setdefault('page', 1)
    inputs.setdefault('page_size', 50)
    return True, ''


def validate_search_artifacts(inputs, transport):
    if not isinstance(inputs, dict):
        return False, 'inputs must be an object'
    _strip_field(inputs, 'q')
    if 'q' not in inputs or not isinstance(inputs.get('q'), str):
        return False, 'q is required and must be a string'
    if 'limit' in inputs and inputs['limit'] is not None:
        if not _is_int(inputs['limit']) or inputs['limit'] <= 0:
            return False, 'limit must be an integer > 0'
    inputs.setdefault('limit', 50)
    return True, ''


RULES = [
    {'rule': 'never_execute_content', 'fn': 'validate_never_execute_content'},
    {'rule': 'ops_enforces_1mb_limit', 'fn': 'validate_ops_enforces_1mb_limit'},
    {'action': 'create_artifact', 'fn': 'validate_create_artifact'},
    {'action': 'create_artifact', 'rule': 'never_execute_content', 'fn': 'validate_never_execute_content'},
    {'action': 'get_artifact', 'fn': 'validate_get_artifact'},
    {'action': 'delete_artifact', 'fn': 'validate_delete_artifact'},
    {'action': 'count_artifacts', 'fn': 'validate_count_artifacts'},
    {'action': 'storage_bytes', 'fn': 'validate_storage_bytes'},
    {'action': 'list_artifacts', 'fn': 'validate_list_artifacts'},
    {'action': 'search_artifacts', 'fn': 'validate_search_artifacts'},
    {'action': 'list_all', 'fn': 'validate_list_all'},
    {'action': 'clear_all', 'fn': 'validate_clear_all'},
    {'action': 'insert_with_id', 'fn': 'validate_insert_with_id'},
    {'action': 'insert_with_id', 'rule': 'never_execute_content', 'fn': 'validate_never_execute_content'},
]
