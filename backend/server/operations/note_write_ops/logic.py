import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['count_notes', 'create_note', 'get_note', 'update_note']}]

ROUTES = [
    {
        'route_id': 'note_write_ops.create_note',
        'action': 'create_note',
        'inputs': {'title': 'string', 'body': 'string?', 'tags': 'list?', 'pinned': 'boolean?'},
        'outputs': {'status_code': 'int', 'note': 'dict?', 'error': 'string?'},
    },
    {
        'route_id': 'note_write_ops.update_note',
        'action': 'update_note',
        'inputs': {'id': 'int', 'title': 'string?', 'body': 'string?', 'tags': 'list?', 'pinned': 'boolean?'},
        'outputs': {'status_code': 'int', 'note': 'dict?', 'error': 'string?'},
    },
]

RULES = {
    'create_note': {
        'auth': 'passcode',
        'title': 'required trimmed non-empty <=500',
        'body': '<=100000 default \'\'',
        'tags': 'max20 each<=50 trimmed',
        'pinned': 'bool default false',
        'count': 'count>=2000 ->400',
    },
    'update_note': {
        'auth': 'passcode',
        'partial': 'fields optional same validations',
        'title': 'optional trimmed non-empty <=500',
        'body': 'optional <=100000',
        'tags': 'optional max20 each<=50 trimmed',
        'pinned': 'optional bool',
        'get_note': '404 first',
        'updated_at': 'now',
    },
}


def _serialize_note(note):
    if not isinstance(note, dict):
        note = {}
    tags_json = note.get('tags_json')
    if isinstance(tags_json, str):
        try:
            parsed = json.loads(tags_json)
            parsed_tags = parsed if isinstance(parsed, list) else []
        except Exception:
            parsed_tags = []
    elif isinstance(note.get('tags'), list):
        parsed_tags = note.get('tags')
    else:
        parsed_tags = []
    if isinstance(note.get('pinned'), bool):
        parsed_pinned = note.get('pinned')
    elif 'pinned_int' in note and note.get('pinned_int') is not None:
        parsed_pinned = bool(note.get('pinned_int'))
    else:
        parsed_pinned = False
    return {
        'id': note.get('id'),
        'title': note.get('title'),
        'body': note.get('body') or '',
        'tags': parsed_tags,
        'pinned': parsed_pinned,
        'created_at': note.get('created_at'),
        'updated_at': note.get('updated_at'),
    }


def _validate_tags(raw_tags):
    # returns (cleaned_list, error_or_None)
    if not isinstance(raw_tags, list):
        return None, 'tags must be a list'
    cleaned = []
    for item in raw_tags:
        if not isinstance(item, str):
            return None, 'tags must be strings'
        trimmed = item.strip()
        if trimmed == '':
            continue
        if len(trimmed) > 50:
            return None, 'tag too long'
        cleaned.append(trimmed)
    if len(cleaned) > 20:
        return None, 'too many tags'
    return cleaned, None


def _create_note(inputs, transport):
    # title validation
    if 'title' not in inputs or inputs.get('title') is None:
        return {'status_code': 400, 'error': 'title is required', 'note': None}
    title = inputs.get('title')
    if not isinstance(title, str):
        return {'status_code': 400, 'error': 'title must be a string', 'note': None}
    trimmed_title = title.strip()
    if trimmed_title == '':
        return {'status_code': 400, 'error': 'title must be non-empty', 'note': None}
    if len(trimmed_title) > 500:
        return {'status_code': 400, 'error': 'title too long', 'note': None}
    # body validation
    body = ''
    if 'body' in inputs and inputs.get('body') is not None:
        body = inputs.get('body')
        if not isinstance(body, str):
            return {'status_code': 400, 'error': 'body must be a string', 'note': None}
        if len(body) > 100000:
            return {'status_code': 400, 'error': 'body too long', 'note': None}
    # tags validation
    tags_list = []
    if 'tags' in inputs and inputs.get('tags') is not None:
        cleaned, err = _validate_tags(inputs.get('tags'))
        if err is not None:
            return {'status_code': 400, 'error': err, 'note': None}
        tags_list = cleaned
    # pinned validation
    pinned = False
    if 'pinned' in inputs and inputs.get('pinned') is not None:
        pinned = inputs.get('pinned')
        if not isinstance(pinned, bool):
            return {'status_code': 400, 'error': 'pinned must be a boolean', 'note': None}
    # count check
    count_result = transport['call_db']('db/notes', 'count_notes', {})
    count = _resolve_count(count_result)
    if count >= 2000:
        return {'status_code': 400, 'error': 'note limit reached', 'note': None}
    now = datetime.now(timezone.utc).isoformat()
    tags_json = json.dumps(tags_list)
    pinned_int = 1 if pinned else 0
    result = transport['call_db']('db/notes', 'create_note', {'title': trimmed_title, 'body': body, 'tags_json': tags_json, 'pinned_int': pinned_int, 'created_at': now, 'updated_at': now})
    note = _extract_note(result)
    serialized = _serialize_note(note)
    return {'status_code': 201, 'note': serialized}


def _update_note(inputs, transport):
    note_id = inputs.get('id')
    if isinstance(note_id, bool) or not isinstance(note_id, int) or note_id <= 0:
        return {'status_code': 400, 'error': 'id must be a positive integer', 'note': None}
    # FIRST get_note before other field validation
    get_result = transport['call_db']('db/notes', 'get_note', {'id': note_id})
    existing = _extract_note(get_result)
    if existing is None or (isinstance(existing, dict) and existing == {}):
        return {'status_code': 404, 'error': 'note not found', 'note': None}
    # partial fields: present = key exists and is not None
    trimmed_title = None
    body_val = None
    tags_json_val = None
    pinned_int_val = None
    if 'title' in inputs and inputs.get('title') is not None:
        title = inputs.get('title')
        if not isinstance(title, str):
            return {'status_code': 400, 'error': 'title must be a string', 'note': None}
        trimmed_title = title.strip()
        if trimmed_title == '':
            return {'status_code': 400, 'error': 'title must be non-empty', 'note': None}
        if len(trimmed_title) > 500:
            return {'status_code': 400, 'error': 'title too long', 'note': None}
    if 'body' in inputs and inputs.get('body') is not None:
        body_val = inputs.get('body')
        if not isinstance(body_val, str):
            return {'status_code': 400, 'error': 'body must be a string', 'note': None}
        if len(body_val) > 100000:
            return {'status_code': 400, 'error': 'body too long', 'note': None}
    if 'tags' in inputs and inputs.get('tags') is not None:
        cleaned, err = _validate_tags(inputs.get('tags'))
        if err is not None:
            return {'status_code': 400, 'error': err, 'note': None}
        tags_json_val = json.dumps(cleaned)
    if 'pinned' in inputs and inputs.get('pinned') is not None:
        pinned = inputs.get('pinned')
        if not isinstance(pinned, bool):
            return {'status_code': 400, 'error': 'pinned must be a boolean', 'note': None}
        pinned_int_val = 1 if pinned else 0
    now = datetime.now(timezone.utc).isoformat()
    result = transport['call_db']('db/notes', 'update_note', {'id': note_id, 'title': trimmed_title, 'body': body_val, 'tags_json': tags_json_val, 'pinned_int': pinned_int_val, 'updated_at': now})
    note = _extract_note(result)
    serialized = _serialize_note(note)
    return {'status_code': 200, 'note': serialized}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if action == 'create_note':
        return _create_note(inputs, transport)
    if action == 'update_note':
        return _update_note(inputs, transport)
    return {'status_code': 400, 'error': 'unknown action'}


def _resolve_count(result):
    if isinstance(result, bool):
        return 0
    if isinstance(result, int):
        return result
    if isinstance(result, dict):
        for _key in ('count', 'total'):
            if _key in result:
                _val = result.get(_key)
                if isinstance(_val, bool):
                    return 0
                if isinstance(_val, int):
                    return _val
                return 0
        return 0
    if isinstance(result, list):
        return len(result)
    return 0


def _extract_note(result):
    if not isinstance(result, dict):
        return None
    _note_keys = ('id', 'title', 'body', 'created_at', 'updated_at', 'tags', 'tags_json', 'pinned', 'pinned_int')
    for _key in ('note', 'data', 'row', 'result'):
        if _key in result:
            _val = result.get(_key)
            if isinstance(_val, dict):
                if any(_k in _val for _k in _note_keys):
                    return _val
                _nested = _extract_note(_val)
                return _nested if _nested is not None else _val
            if _val is None:
                if _key == 'note':
                    return None
                continue
            return None
    return result
