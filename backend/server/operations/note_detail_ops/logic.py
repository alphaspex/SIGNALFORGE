import json

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['get_note', 'delete_note']}]
RULES = {
    'get_note': 'id must be a positive integer',
    'delete_note': 'id must be a positive integer',
}


def _validate_id(inputs):
    if not isinstance(inputs, dict):
        return None
    note_id = inputs.get('id')
    if isinstance(note_id, bool) or not isinstance(note_id, int) or note_id <= 0:
        return None
    return note_id


def _call_db(transport, action, payload):
    call_db = transport.get('call_db') if isinstance(transport, dict) else None
    if not callable(call_db):
        raise RuntimeError('call_db unavailable')
    return call_db('db/notes', action, payload)


def _extract_note(result):
    if not isinstance(result, dict):
        return None
    note = result.get('note')
    if not note or not isinstance(note, dict):
        return None
    return note


def _normalize_note(note, fallback_id):
    raw_id = note.get('id', fallback_id)
    if isinstance(raw_id, bool) or not isinstance(raw_id, int):
        try:
            raw_id = int(raw_id)
        except Exception:
            raw_id = fallback_id
    title = note.get('title')
    if title is None:
        title = ''
    body = note.get('body')
    if body is None:
        body = ''
    created_at = note.get('created_at')
    updated_at = note.get('updated_at')
    tags = []
    existing_tags = note.get('tags')
    if isinstance(existing_tags, list):
        tags = list(existing_tags)
    elif 'tags_json' in note:
        tags_json = note.get('tags_json')
        if isinstance(tags_json, list):
            tags = list(tags_json)
        elif isinstance(tags_json, str) and tags_json.strip():
            try:
                parsed = json.loads(tags_json)
            except Exception:
                parsed = None
            if isinstance(parsed, list):
                tags = list(parsed)
            else:
                tags = []
        else:
            tags = []
    else:
        tags = []
    if 'pinned_int' in note:
        pinned = bool(note.get('pinned_int'))
    elif 'pinned' in note:
        pinned = bool(note.get('pinned'))
    else:
        pinned = False
    return {
        'id': raw_id,
        'title': title,
        'body': body,
        'created_at': created_at,
        'updated_at': updated_at,
        'tags': tags,
        'pinned': pinned,
    }


def _get_note(inputs, transport):
    note_id = _validate_id(inputs)
    if note_id is None:
        return {'status_code': 400, 'error': 'id must be a positive integer'}
    try:
        result = _call_db(transport, 'get_note', {'id': note_id})
    except Exception:
        return {'status_code': 404, 'error': 'note not found'}
    note = _extract_note(result)
    if not note:
        return {'status_code': 404, 'error': 'note not found'}
    return {'status_code': 200, 'note': _normalize_note(note, note_id)}


def _delete_note(inputs, transport):
    note_id = _validate_id(inputs)
    if note_id is None:
        return {'status_code': 400, 'error': 'id must be a positive integer'}
    try:
        result = _call_db(transport, 'get_note', {'id': note_id})
    except Exception:
        return {'status_code': 404, 'error': 'note not found'}
    note = _extract_note(result)
    if not note:
        return {'status_code': 404, 'error': 'note not found'}
    try:
        delete_result = _call_db(transport, 'delete_note', {'id': note_id})
    except Exception:
        return {'status_code': 404, 'error': 'note not found'}
    if not isinstance(delete_result, dict) or delete_result.get('deleted') is not True:
        return {'status_code': 404, 'error': 'note not found'}
    return {'status_code': 200, 'deleted': True, 'id': note_id}


ROUTES = {
    'get_note': _get_note,
    'delete_note': _delete_note,
}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    handler = ROUTES.get(action)
    if handler is None:
        return {'status_code': 400, 'error': 'unknown action'}
    return handler(inputs, transport)
