import json

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['list_notes', 'count_notes']}]
ROUTES = [{'action': 'list_notes'}]
RULES = {'list_notes': 'auth passcode handled by bridge; page>=1 default 1 else 400; page_size>=1 default 50 else 400; pinned true/false/1/0 converted to pinned_int 1/0, missing/empty means no filter, other values 400; never pass created_at to db/notes'}

def _error(status_code, error, page, page_size):
    return {'status_code': status_code, 'error': error, 'items': [], 'page': page, 'page_size': page_size, 'pages': 0}

def _parse_int_param(raw, default):
    if raw is None: return default, True
    if isinstance(raw, bool): return default, False
    if isinstance(raw, int): return (raw, True) if raw >= 1 else (default, False)
    if isinstance(raw, float): return (int(raw), True) if raw.is_integer() and int(raw) >= 1 else (default, False)
    if isinstance(raw, str):
        s = raw.strip()
        if s == '': return default, True
        try: p = int(s)
        except Exception: return default, False
        return (p, True) if p >= 1 else (default, False)
    return default, False

def _parse_pinned(raw):
    if raw is None: return None, True
    if isinstance(raw, bool): return (1 if raw else 0), True
    if isinstance(raw, int): return (raw, True) if raw in (0, 1) else (None, False)
    if isinstance(raw, str):
        s = raw.strip().lower()
        if s == '': return None, True
        if s in ('true', '1'): return 1, True
        if s in ('false', '0'): return 0, True
        return None, False
    return None, False

def _parse_string_filter(raw):
    if raw is None: return None, True
    if isinstance(raw, str): return (raw.strip() or None), True
    return None, False

def _to_int_or_none(raw):
    if raw is None or isinstance(raw, bool): return None
    if isinstance(raw, int): return raw
    if isinstance(raw, float): return int(raw) if raw.is_integer() else None
    if isinstance(raw, str):
        s = raw.strip()
        if s == '': return None
        try: return int(s)
        except Exception: return None
    return None

def _parse_tags(item):
    v = item.get('tags_json') if 'tags_json' in item else item.get('tags')
    if isinstance(v, list): return v
    if isinstance(v, str) and v.strip() != '':
        try: p = json.loads(v)
        except Exception: return []
        return p if isinstance(p, list) else []
    return []

def _pinned_bool(item):
    v = item.get('pinned_int') if item.get('pinned_int') is not None else item.get('pinned')
    if isinstance(v, bool): return v
    if isinstance(v, str): return v.strip().lower() in ('1', 'true')
    return v in (1, True, '1', 'true')

def _transform_item(item):
    if not isinstance(item, dict): item = {}
    b = item.get('body')
    return {'id': item.get('id'), 'title': item.get('title'), 'body': '' if b is None else b, 'tags': _parse_tags(item), 'pinned': _pinned_bool(item), 'created_at': item.get('created_at'), 'updated_at': item.get('updated_at')}

def _downstream_error(result, page, page_size):
    st = result.get('status_code') if isinstance(result, dict) else None
    has = isinstance(result, dict) and bool(result.get('error'))
    bad = isinstance(st, int) and not isinstance(st, bool) and st >= 400
    if not has and not bad: return None
    code = st if bad else (400 if has else 500)
    msg = result.get('error') if isinstance(result, dict) else None
    if not isinstance(msg, str) or msg == '': msg = str(msg) if msg else 'db error'
    return _error(code, msg, page, page_size)

def handle(inputs, transport):
    if not isinstance(inputs, dict): inputs = {}
    if not isinstance(transport, dict): transport = {}
    action = transport.get('action') or inputs.get('action')
    page_int, page_ok = _parse_int_param(inputs.get('page'), 1)
    page_size_int, size_ok = _parse_int_param(inputs.get('page_size'), 50)
    if action is not None and action != 'list_notes': return _error(400, 'unknown action', page_int, page_size_int)
    if not page_ok: return _error(400, 'page must be >= 1', page_int, page_size_int)
    if not size_ok: return _error(400, 'page_size must be >= 1', page_int, page_size_int)
    pinned_int, pinned_ok = _parse_pinned(inputs.get('pinned'))
    if not pinned_ok: return _error(400, 'pinned must be true or false', page_int, page_size_int)
    q_val, q_ok = _parse_string_filter(inputs.get('q'))
    if not q_ok: return _error(400, 'q must be a string', page_int, page_size_int)
    tag_val, tag_ok = _parse_string_filter(inputs.get('tag'))
    if not tag_ok: return _error(400, 'tag must be a string', page_int, page_size_int)
    args = {'page': page_int, 'page_size': page_size_int}
    if pinned_int is not None: args['pinned_int'] = pinned_int
    if q_val: args['q'] = q_val
    if tag_val: args['tag'] = tag_val
    call_db = transport.get('call_db')
    if not callable(call_db): return _error(500, 'db unavailable', page_int, page_size_int)
    try: result = call_db('db/notes', 'list_notes', args)
    except Exception as exc: return _error(500, str(exc) or 'db error', page_int, page_size_int)
    if not isinstance(result, dict): return _error(500, 'db error', page_int, page_size_int)
    err = _downstream_error(result, page_int, page_size_int)
    if err is not None: return err
    raw = result.get('items') if isinstance(result.get('items'), list) else []
    items = [_transform_item(x) for x in raw]
    total = _to_int_or_none(result.get('total')) if 'total' in result else None
    if total is None:
        try: counted = call_db('db/notes', 'count_notes', {})
        except Exception: counted = None
        if isinstance(counted, dict) and _downstream_error(counted, page_int, page_size_int) is None:
            total = _to_int_or_none(counted.get('total')) if 'total' in counted else _to_int_or_none(counted.get('count'))
    if total is None: total = len(items)
    if total < 0: total = 0
    page_out = _to_int_or_none(result.get('page')) if 'page' in result else None
    if page_out is None or page_out < 1: page_out = page_int
    pages = _to_int_or_none(result.get('pages')) if 'pages' in result else None
    if pages is None: pages = 0 if total == 0 else -(-total // page_size_int)
    if pages < 0: pages = 0
    return {'status_code': 200, 'items': items, 'page': page_out, 'page_size': page_size_int, 'pages': pages, 'total': total}
