import math
from datetime import datetime, date, time

ALLOWED_CALLERS = ['frontend']
OUTBOUND_BRIDGES = [{'target': 'db/run_events', 'actions': ['list_run_events']}]
ROUTES = {
    'list_run_events': {
        'method': 'GET', 'auth': 'passcode',
        'inputs': {'task_id': 'int?', 'type': 'string?', 'severity': 'string?', 'date_from': 'string?', 'date_to': 'string?', 'page': 'int?'},
        'outputs': {'status_code': 'int', 'items': 'list', 'total': 'int', 'page': 'int', 'page_size': 'int', 'pages': 'int', 'error': 'string?'},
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


def _error(message):
    return {'status_code': 400, 'error': message}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_iso(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        if len(text) == 10 and text[4] == '-' and text[7] == '-':
            return datetime.combine(date.fromisoformat(text), time.min)
        if text.endswith(('Z', 'z')):
            text = text[:-1] + '+00:00'
        return datetime.fromisoformat(text)
    except Exception:
        return None


def _naive(dt):
    return dt.replace(tzinfo=None) if dt.tzinfo is not None else dt


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = transport.get('action') if isinstance(transport, dict) else None
    if not action:
        action = inputs.get('action')
    if action != 'list_run_events':
        return {'status_code': 400, 'error': 'unknown action'}
    task_id = inputs.get('task_id')
    if task_id is not None and (not _is_int(task_id) or task_id <= 0):
        return _error('task_id must be a positive integer')
    type_value = inputs.get('type')
    if type_value is not None and type_value not in _VALID_TYPES:
        return _error('type must be one of: message, decision, tool_result, error, status_change')
    severity = inputs.get('severity')
    if severity is not None and severity not in _VALID_SEVERITIES:
        return _error('severity must be one of: info, warning, error')
    date_from = inputs.get('date_from')
    parsed_from = _parse_iso(date_from) if date_from is not None else None
    if date_from is not None and parsed_from is None:
        return _error('date_from must be a valid ISO-8601 date/datetime string')
    date_to = inputs.get('date_to')
    parsed_to = _parse_iso(date_to) if date_to is not None else None
    if date_to is not None and parsed_to is None:
        return _error('date_to must be a valid ISO-8601 date/datetime string')
    if parsed_from is not None and parsed_to is not None and _naive(parsed_from) > _naive(parsed_to):
        return _error('date_from must be less than or equal to date_to')
    page_raw = inputs.get('page')
    if page_raw is None:
        page = 1
    else:
        if _is_int(page_raw):
            page = page_raw
        elif isinstance(page_raw, str):
            text = page_raw.strip()
            if '.' in text or 'e' in text.lower():
                return _error('page must be an integer >= 1')
            try:
                page = int(text)
            except Exception:
                return _error('page must be an integer >= 1')
        else:
            return _error('page must be an integer >= 1')
        if page < 1:
            return _error('page must be an integer >= 1')
    try:
        if not isinstance(transport, dict) or transport.get('call_db') is None:
            return {'status_code': 500, 'error': 'db unavailable'}
        result = transport['call_db']('db/run_events', 'list_run_events', {'task_id': task_id, 'type': type_value, 'severity': severity, 'date_from': date_from, 'date_to': date_to, 'page': page, 'page_size': 50})
    except Exception as exc:
        return {'status_code': 500, 'error': str(exc) or 'db error'}
    if not isinstance(result, dict):
        return {'status_code': 500, 'error': 'invalid db response'}
    has_paginated = isinstance(result.get('items'), list) or any(k in result for k in ('total', 'page', 'page_size', 'pages'))
    db_error = result.get('error')
    has_error = bool(db_error.strip()) if isinstance(db_error, str) else bool(db_error)
    if not has_paginated and has_error:
        db_status = result.get('status_code')
        if _is_int(db_status) and db_status in (400, 500):
            return {'status_code': db_status, 'error': db_error}
        markers = ['invalid', 'must be', 'validation', 'required', 'unknown', 'field', 'task_id', 'type', 'severity', 'date_from', 'date_to', 'page']
        code = 400 if any(m in str(db_error).lower() for m in markers) else 500
        return {'status_code': code, 'error': db_error}
    items = result.get('items') if isinstance(result.get('items'), list) else []
    total = result.get('total') if _is_int(result.get('total')) and result.get('total') >= 0 else len(items)
    page_out = result.get('page') if _is_int(result.get('page')) and result.get('page') >= 1 else page
    page_size_out = result.get('page_size') if _is_int(result.get('page_size')) and result.get('page_size') > 0 else 50
    pages_out = result.get('pages') if _is_int(result.get('pages')) and result.get('pages') >= 0 else (math.ceil(total / page_size_out) if total > 0 else 0)
    return {'status_code': 200, 'items': items, 'total': total, 'page': page_out, 'page_size': page_size_out, 'pages': pages_out}
