import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['count_notes', 'create_note', 'get_note', 'update_note']}]
ROUTES = [
    {'route_id': 'note_write_ops.create_note', 'action': 'create_note', 'inputs': {'title': 'string', 'body': 'string?', 'tags': 'list?', 'pinned': 'boolean?'}, 'outputs': {'status_code': 'int', 'note': 'dict?', 'error': 'string?'}},
    {'route_id': 'note_write_ops.update_note', 'action': 'update_note', 'inputs': {'id': 'int', 'title': 'string?', 'body': 'string?', 'tags': 'list?', 'pinned': 'boolean?'}, 'outputs': {'status_code': 'int', 'note': 'dict?', 'error': 'string?'}},
]
RULES = {
    'create_note': {'auth': 'passcode', 'title': 'required trimmed non-empty <=500', 'body': "<=100000 default ''", 'tags': 'max20 each<=50 trimmed', 'pinned': 'bool default false', 'count': 'count>=2000 ->400'},
    'update_note': {'auth': 'passcode', 'partial': 'fields optional same validations', 'title': 'optional trimmed non-empty <=500', 'body': 'optional <=100000', 'tags': 'optional max20 each<=50 trimmed', 'pinned': 'optional bool', 'get_note': '404 first'},
}


def _serialize_note(note):
    if not isinstance(note, dict):
        note = {}
    tags = []
    if isinstance(note.get('tags_json'), str):
        try:
            parsed = json.loads(note['tags_json'])
            tags = parsed if isinstance(parsed, list) else []
        except Exception:
            tags = []
    elif isinstance(note.get('tags'), list):
        tags = note['tags']
    if isinstance(note.get('pinned'), bool):
        pinned = note['pinned']
    elif note.get('pinned_int') is not None:
        pinned = bool(note['pinned_int'])
    else:
        pinned = False
    return {'id': note.get('id'), 'title': note.get('title'), 'body': note.get('body') or '', 'tags': tags, 'pinned': pinned, 'created_at': note.get('created_at'), 'updated_at': note.get('updated_at')}


def _validate_tags(raw):
    if not isinstance(raw, list):
        return None, 'tags must be a list'
    cleaned = []
    for item in raw:
        if not isinstance(item, str):
            return None, 'tags must be strings'
        t = item.strip()
        if not t:
            continue
        if len(t) > 50:
            return None, 'tag too long'
        cleaned.append(t)
    if len(cleaned) > 20:
        return None, 'too many tags'
    return cleaned, None


def _resolve_count(result):
    if isinstance(result, bool):
        return 0
    if isinstance(result, int):
        return result
    if isinstance(result, dict):
        for k in ('count', 'total'):
            if k in result:
                v = result[k]
                return v if isinstance(v, int) and not isinstance(v, bool) else 0
        return 0
    if isinstance(result, list):
        return len(result)
    return 0


def _extract_note(result):
    if not isinstance(result, dict):
        return None
    for k in ('note', 'data', 'row', 'result'):
        if k in result:
            v = result[k]
            if isinstance(v, dict):
                return v
            if v is None:
                if k == 'note':
                    return None
                continue
            return None
    return result


def _err(msg):
    return {'status_code': 400, 'error': msg, 'note': None}


def _create_note(inputs, transport):
    title = inputs.get('title')
    if title is None:
        return _err('title is required')
    if not isinstance(title, str):
        return _err('title must be a string')
    title = title.strip()
    if not title:
        return _err('title must be non-empty')
    if len(title) > 500:
        return _err('title too long')
    body_present = inputs.get('body') is not None
    body = None
    if body_present:
        body = inputs['body']
        if not isinstance(body, str):
            return _err('body must be a string')
        if len(body) > 100000:
            return _err('body too long')
    tags_present = inputs.get('tags') is not None
    tags_value = None
    if tags_present:
        raw_tags = inputs['tags']
        if isinstance(raw_tags, str):
            tags_value = raw_tags
        elif isinstance(raw_tags, list):
            cleaned, err = _validate_tags(raw_tags)
            if err:
                return _err(err)
            tags_value = json.dumps(cleaned)
        else:
            return _err('tags must be a list')
    pinned = False
    if inputs.get('pinned') is not None:
        pinned = inputs['pinned']
        if not isinstance(pinned, bool):
            return _err('pinned must be a boolean')
    try:
        count_result = transport['call_db']('db/notes', 'count_notes', {})
    except Exception:
        return {'status_code': 500, 'error': 'failed to create note', 'note': None}
    if isinstance(count_result, dict) and isinstance(count_result.get('error'), str) and count_result.get('error'):
        sc = count_result.get('status_code')
        if isinstance(sc, bool) or not isinstance(sc, int) or not (400 <= sc <= 599):
            sc = 500
        return {'status_code': sc, 'error': count_result['error'], 'note': None}
    if _resolve_count(count_result) >= 2000:
        return {'status_code': 400, 'error': 'note limit reached', 'note': None}
    now = datetime.now(timezone.utc).isoformat()
    payload = {'title': title}
    if body_present:
        payload['body'] = body
    if tags_present:
        payload['tags'] = tags_value
    payload['pinned_int'] = 1 if pinned is True else 0
    payload['created_at'] = now
    try:
        result = transport['call_db']('db/notes', 'create_note', payload)
    except Exception:
        return {'status_code': 500, 'error': 'failed to create note', 'note': None}
    if isinstance(result, dict) and isinstance(result.get('error'), str) and result.get('error'):
        sc = result.get('status_code')
        if isinstance(sc, bool) or not isinstance(sc, int) or not (400 <= sc <= 599):
            sc = 500
        return {'status_code': sc, 'error': result['error'], 'note': None}
    extracted = _extract_note(result)
    if extracted is None or (isinstance(extracted, dict) and extracted == {}):
        sc = result.get('status_code') if isinstance(result, dict) else None
        if isinstance(sc, bool) or not isinstance(sc, int) or not (400 <= sc <= 599):
            sc = 500
        msg = result.get('error') if isinstance(result, dict) and isinstance(result.get('error'), str) and result.get('error') else 'failed to create note'
        return {'status_code': sc, 'error': msg, 'note': None}
    return {'status_code': 201, 'note': _serialize_note(extracted)}


def _update_note(inputs, transport):
    nid = inputs.get('id')
    if isinstance(nid, bool) or not isinstance(nid, int) or nid <= 0:
        return _err('id must be a positive integer')
    try:
        get_result = transport['call_db']('db/notes', 'get_note', {'id': nid})
    except Exception:
        return {'status_code': 500, 'error': 'failed to update note', 'note': None}
    if isinstance(get_result, dict) and isinstance(get_result.get('error'), str) and get_result.get('error'):
        sc = get_result.get('status_code')
        if isinstance(sc, bool) or not isinstance(sc, int) or not (400 <= sc <= 599):
            sc = 500
        return {'status_code': sc, 'error': get_result['error'], 'note': None}
    existing = _extract_note(get_result)
    if existing is None or (isinstance(existing, dict) and existing == {}):
        return {'status_code': 404, 'error': 'note not found', 'note': None}
    payload = {'id': nid}
    if inputs.get('title') is not None:
        t = inputs['title']
        if not isinstance(t, str):
            return _err('title must be a string')
        t = t.strip()
        if not t:
            return _err('title must be non-empty')
        if len(t) > 500:
            return _err('title too long')
        payload['title'] = t
    if inputs.get('body') is not None:
        b = inputs['body']
        if not isinstance(b, str):
            return _err('body must be a string')
        if len(b) > 100000:
            return _err('body too long')
        payload['body'] = b
    if inputs.get('tags') is not None:
        raw_tags = inputs['tags']
        if isinstance(raw_tags, str):
            payload['tags'] = raw_tags
        elif isinstance(raw_tags, list):
            cleaned, err = _validate_tags(raw_tags)
            if err:
                return _err(err)
            payload['tags'] = json.dumps(cleaned)
        else:
            return _err('tags must be a list')
    if inputs.get('pinned') is not None:
        p = inputs['pinned']
        if not isinstance(p, bool):
            return _err('pinned must be a boolean')
        payload['pinned_int'] = 1 if p else 0
    try:
        result = transport['call_db']('db/notes', 'update_note', payload)
    except Exception:
        return {'status_code': 500, 'error': 'failed to update note', 'note': None}
    if isinstance(result, dict) and isinstance(result.get('error'), str) and result.get('error'):
        sc = result.get('status_code')
        if isinstance(sc, bool) or not isinstance(sc, int) or not (400 <= sc <= 599):
            sc = 500
        return {'status_code': sc, 'error': result['error'], 'note': None}
    extracted = _extract_note(result)
    if extracted is None or (isinstance(extracted, dict) and extracted == {}):
        sc = result.get('status_code') if isinstance(result, dict) else None
        if isinstance(sc, bool) or not isinstance(sc, int) or not (400 <= sc <= 599):
            sc = 500
        msg = result.get('error') if isinstance(result, dict) and isinstance(result.get('error'), str) and result.get('error') else 'failed to update note'
        return {'status_code': sc, 'error': msg, 'note': None}
    return {'status_code': 200, 'note': _serialize_note(extracted)}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = transport.get('action') if isinstance(transport, dict) else None
    if not action:
        action = inputs.get('action')
    if action == 'create_note':
        return _create_note(inputs, transport)
    if action == 'update_note':
        return _update_note(inputs, transport)
    return {'status_code': 400, 'error': 'unknown action'}
