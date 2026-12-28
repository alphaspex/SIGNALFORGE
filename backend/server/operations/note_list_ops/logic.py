import json

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['list_notes']}]
ROUTES = [{'action': 'list_notes'}]
RULES = {
    'list_notes': 'auth passcode handled by bridge; page>=1 default 1; pinned parsing: missing/None/empty -> no filter, True/true/1/1 -> pinned_int=1, False/false/0/0 -> pinned_int=0, other -> 400; page_size fixed 50; ordering pinned DESC, updated_at DESC performed by db/notes list_notes'
}

PAGE_SIZE = 50


def _error(status_code, error, page, page_size=50):
    return {
        'status_code': status_code,
        'error': error,
        'items': [],
        'total': 0,
        'page': page,
        'page_size': page_size,
        'pages': 0,
    }


def _parse_page(raw):
    # Returns (page_int, is_valid)
    if raw is None:
        return 1, True
    if isinstance(raw, bool):
        return 1, False
    if isinstance(raw, int):
        if raw < 1:
            return 1, False
        return raw, True
    if isinstance(raw, float):
        if raw.is_integer() and int(raw) >= 1:
            return int(raw), True
        return 1, False
    if isinstance(raw, str):
        stripped = raw.strip()
        if stripped == '':
            return 1, True
        try:
            parsed = int(stripped)
        except Exception:
            return 1, False
        if parsed < 1:
            return 1, False
        return parsed, True
    return 1, False


def _parse_page_size(raw):
    # Returns (page_size_int, is_valid)
    if raw is None:
        return 50, True
    if isinstance(raw, bool):
        return 50, False
    if isinstance(raw, int):
        if raw < 1:
            return 50, False
        return raw, True
    if isinstance(raw, float):
        if raw.is_integer() and int(raw) >= 1:
            return int(raw), True
        return 50, False
    if isinstance(raw, str):
        stripped = raw.strip()
        if stripped == '':
            return 50, True
        try:
            parsed = int(stripped)
        except Exception:
            return 50, False
        if parsed < 1:
            return 50, False
        return parsed, True
    return 50, False

def _parse_pinned(raw):
    # Returns (pinned_int_or_None, is_valid)
    if raw is None:
        return None, True
    if isinstance(raw, bool):
        return (1 if raw else 0), True
    if isinstance(raw, int):
        if raw == 1:
            return 1, True
        if raw == 0:
            return 0, True
        return None, False
    if isinstance(raw, str):
        stripped = raw.strip()
        if stripped == '':
            return None, True
        lowered = stripped.lower()
        if lowered in ('true', '1'):
            return 1, True
        if lowered in ('false', '0'):
            return 0, True
        return None, False
    return None, False


def _parse_string_filter(raw):
    # Returns (value_or_None, is_valid)
    if raw is None:
        return None, True
    if isinstance(raw, str):
        stripped = raw.strip()
        if stripped == '':
            return None, True
        return stripped, True
    return None, False


def _parse_tags(item):
    tags_json = item.get('tags_json') if isinstance(item, dict) else None
    if tags_json is None:
        return []
    if isinstance(tags_json, list):
        return tags_json
    if isinstance(tags_json, str):
        if tags_json.strip() == '':
            return []
        try:
            parsed = json.loads(tags_json)
        except Exception:
            return []
        if isinstance(parsed, list):
            return parsed
        return []
    return []


def _parse_pinned_item(item):
    if not isinstance(item, dict):
        return False
    if 'pinned_int' in item and item.get('pinned_int') is not None:
        val = item.get('pinned_int')
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.strip().lower() in ('1', 'true')
        return val in (1, True, '1', 'true')
    if 'pinned' in item and item.get('pinned') is not None:
        val = item.get('pinned')
        if isinstance(val, bool):
            return val
        if isinstance(val, str):
            return val.strip().lower() in ('1', 'true')
        return val in (1, True, '1', 'true')
    return False


def _transform_item(item):
    if not isinstance(item, dict):
        item = {}
    body = item.get('body')
    if body is None:
        body = ''
    return {
        'id': item.get('id'),
        'title': item.get('title'),
        'body': body,
        'tags': _parse_tags(item),
        'pinned': _parse_pinned_item(item),
        'created_at': item.get('created_at'),
        'updated_at': item.get('updated_at'),
    }


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    page_int, page_valid = _parse_page(inputs.get('page'))
    page_size_int, page_size_valid = _parse_page_size(inputs.get('page_size'))
    if action is not None and action != 'list_notes':
        return _error(400, 'unknown action', 1, page_size_int)
    if not page_valid:
        return _error(400, 'page must be >= 1', 1, page_size_int)
    if not page_size_valid:
        return _error(400, 'page_size must be >= 1', page_int, page_size_int)
    pinned_int, pinned_valid = _parse_pinned(inputs.get('pinned'))
    if not pinned_valid:
        return _error(400, 'pinned must be true or false', page_int, page_size_int)
    q_val, q_valid = _parse_string_filter(inputs.get('q'))
    if not q_valid:
        return _error(400, 'q must be a string', page_int, page_size_int)
    tag_val, tag_valid = _parse_string_filter(inputs.get('tag'))
    if not tag_valid:
        return _error(400, 'tag must be a string', page_int, page_size_int)
    args = {'page': page_int, 'page_size': page_size_int}
    if pinned_int is not None:
        args['pinned_int'] = pinned_int
    if q_val:
        args['q'] = q_val
    if tag_val:
        args['tag'] = tag_val
    try:
        call_db = transport.get('call_db')
        if not callable(call_db):
            return _error(500, 'db unavailable', page_int, page_size_int)
        result = call_db('db/notes', 'list_notes', args)
    except Exception as exc:
        return _error(500, str(exc) or 'db error', page_int, page_size_int)
    if not isinstance(result, dict):
        return _error(500, 'db error', page_int, page_size_int)
    downstream_status = result.get('status_code')
    has_error = 'error' in result and result.get('error')
    if has_error or (isinstance(downstream_status, int) and not isinstance(downstream_status, bool) and downstream_status >= 400):
        if isinstance(downstream_status, int) and not isinstance(downstream_status, bool):
            status_code = downstream_status
        elif has_error:
            status_code = 400
        else:
            status_code = 500
        error_msg = result.get('error')
        if not isinstance(error_msg, str) or error_msg == '':
            error_msg = str(error_msg) if error_msg else 'db error'
        return _error(status_code, error_msg, page_int, page_size_int)
    raw_items = result.get('items')
    if not isinstance(raw_items, list):
        raw_items = []
    items = [_transform_item(it) for it in raw_items]
    try:
        total = int(result.get('total') or len(items))
    except Exception:
        total = len(items)
    try:
        page_out = int(result.get('page') or page_int)
    except Exception:
        page_out = page_int
    try:
        pages = int(result.get('pages') or 0)
    except Exception:
        pages = 0
    return {
        'status_code': 200,
        'items': items,
        'total': total,
        'page': page_out,
        'page_size': page_size_int,
        'pages': pages,
    }
