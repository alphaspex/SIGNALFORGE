import math
from datetime import datetime, date, time

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/run_events', 'actions': ['list_run_events']}]

ROUTES = {
    'list_run_events': {
        'method': 'GET',
        'auth': 'passcode',
        'inputs': {
            'task_id': 'int?',
            'type': 'string?',
            'severity': 'string?',
            'date_from': 'string?',
            'date_to': 'string?',
            'page': 'int?',
        },
        'outputs': {
            'status_code': 'int',
            'items': 'list',
            'total': 'int',
            'page': 'int',
            'page_size': 'int',
            'pages': 'int',
            'error': 'string?',
        },
    }
}

RULES = {
    'list_run_events': (
        'passcode auth (enforced by bridge); '
        'validation: task_id must be int (bool invalid) and >0 if present; '
        'type must be one of message, decision, tool_result, error, status_change if present; '
        'severity must be one of info, warning, error if present; '
        'date_from and date_to must be valid ISO-8601 date/datetime strings if present and date_from <= date_to; '
        'page defaults to 1 and must be int (bool invalid) >=1 if present; '
        'page_size fixed 50; ordering created_at DESC delegated to DB.'
    )
}

_VALID_TYPES = ['message', 'decision', 'tool_result', 'error', 'status_change']
_VALID_SEVERITIES = ['info', 'warning', 'error']
_ITEM_FIELDS = ['id', 'task_id', 'task_title', 'type', 'content', 'severity', 'created_at']


def _error(message):
    return {'status_code': 400, 'error': message}


def _parse_iso(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        # Date only
        if len(text) == 10 and text[4] == '-' and text[7] == '-':
            d = date.fromisoformat(text)
            return datetime.combine(d, time.min)
        normalized = text
        if normalized.endswith('Z') or normalized.endswith('z'):
            normalized = normalized[:-1] + '+00:00'
        parsed = datetime.fromisoformat(normalized)
        return parsed
    except Exception:
        return None


def _normalize_for_compare(dt):
    # Make aware datetimes comparable with naive by converting aware to naive UTC-ish
    try:
        if dt.tzinfo is not None:
            return dt.replace(tzinfo=None)
        return dt
    except Exception:
        return dt


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if action != 'list_run_events':
        return {'status_code': 400, 'error': 'unknown action'}

    # task_id validation
    task_id = inputs.get('task_id')
    if task_id is not None:
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
            return _error('task_id must be a positive integer')

    # type validation
    type_value = inputs.get('type')
    if type_value is not None:
        if type_value not in _VALID_TYPES:
            return _error('type must be one of: message, decision, tool_result, error, status_change')

    # severity validation
    severity = inputs.get('severity')
    if severity is not None:
        if severity not in _VALID_SEVERITIES:
            return _error('severity must be one of: info, warning, error')

    # date_from / date_to validation
    date_from = inputs.get('date_from')
    parsed_from = None
    if date_from is not None:
        parsed_from = _parse_iso(date_from)
        if parsed_from is None:
            return _error('date_from must be a valid ISO-8601 date/datetime string')

    date_to = inputs.get('date_to')
    parsed_to = None
    if date_to is not None:
        parsed_to = _parse_iso(date_to)
        if parsed_to is None:
            return _error('date_to must be a valid ISO-8601 date/datetime string')

    if parsed_from is not None and parsed_to is not None:
        try:
            if _normalize_for_compare(parsed_from) > _normalize_for_compare(parsed_to):
                return _error('date_from must be less than or equal to date_to')
        except Exception:
            if str(date_from) > str(date_to):
                return _error('date_from must be less than or equal to date_to')

    # page validation
    page_raw = inputs.get('page')
    if page_raw is None:
        page = 1
    else:
        if isinstance(page_raw, bool):
            return _error('page must be an integer >= 1')
        if isinstance(page_raw, int):
            page = page_raw
        elif isinstance(page_raw, str):
            text = page_raw.strip()
            # Accept numeric string that parses to int (query-string handling, matching task_list_ops)
            try:
                # Reject float-like strings
                if '.' in text or 'e' in text.lower():
                    raise ValueError('invalid page')
                page = int(text)
            except Exception:
                return _error('page must be an integer >= 1')
        else:
            return _error('page must be an integer >= 1')
        if page < 1:
            return _error('page must be an integer >= 1')

    payload = {
        'task_id': task_id if task_id is not None else None,
        'type': type_value if type_value is not None else None,
        'severity': severity if severity is not None else None,
        'date_from': date_from if date_from is not None else None,
        'date_to': date_to if date_to is not None else None,
        'page': page,
        'page_size': 50,
    }

    try:
        call_db = transport.get('call_db') if isinstance(transport, dict) else None
        if call_db is None:
            return {'status_code': 500, 'error': 'db unavailable'}
        result = call_db('db/run_events', 'list_run_events', payload)
    except Exception as exc:
        return {'status_code': 500, 'error': str(exc) or 'db error'}

    if not isinstance(result, dict):
        return {'status_code': 500, 'error': 'invalid db response'}

    db_error = result.get('error')
    has_error = False
    if db_error is not None:
        if isinstance(db_error, str):
            if db_error.strip():
                has_error = True
        elif db_error:
            has_error = True
    if has_error:
        db_status = result.get('status_code')
        if isinstance(db_status, int) and not isinstance(db_status, bool) and db_status in (400, 500):
            return {'status_code': db_status, 'error': db_error}
        err_text = str(db_error).lower()
        validation_markers = ['invalid', 'must be', 'validation', 'required', 'unknown', 'field', 'task_id', 'type', 'severity', 'date_from', 'date_to', 'page']
        if any(marker in err_text for marker in validation_markers):
            return {'status_code': 400, 'error': db_error}
        return {'status_code': 500, 'error': db_error}

    raw_items = result.get('items')
    if not isinstance(raw_items, list):
        raw_items = []

    items = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            items.append({field: None for field in _ITEM_FIELDS})
            continue
        item = {}
        for field in _ITEM_FIELDS:
            item[field] = raw.get(field) if field in raw else None
        items.append(item)

    total = result.get('total')
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        total = len(items)

    result_page = result.get('page')
    if isinstance(result_page, bool) or not isinstance(result_page, int) or result_page < 1:
        result_page = page

    page_size = result.get('page_size')
    if isinstance(page_size, bool) or not isinstance(page_size, int) or page_size <= 0:
        page_size = 50

    pages = result.get('pages')
    if isinstance(pages, bool) or not isinstance(pages, int) or pages < 0:
        pages = int(math.ceil(total / page_size)) if total > 0 else 0

    return {
        'status_code': 200,
        'items': items,
        'total': total,
        'page': result_page,
        'page_size': page_size,
        'pages': pages,
    }
