ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['list_tasks']}]

RULES = {
    'status': ['backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'],
    'priority': ['low', 'medium', 'high', 'urgent'],
    'due_state': ['overdue', 'today', 'upcoming', 'none'],
    'sort': ['updated_desc', 'created_desc', 'due_at_asc', 'priority'],
    'default_sort': 'updated_desc',
    'default_page': 1,
    'page_size': 50,
}

_VALID_STATUS = {'backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'}
_VALID_PRIORITY = {'low', 'medium', 'high', 'urgent'}
_VALID_DUE_STATE = {'overdue', 'today', 'upcoming', 'none'}
_VALID_SORT = {'updated_desc', 'created_desc', 'due_at_asc', 'priority'}


def _is_present(value):
    return value is not None and value != ''


def _list_tasks(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    # Validation in specified order
    status = inputs.get('status')
    if _is_present(status) and status not in _VALID_STATUS:
        return {'error': 'invalid status'}
    priority = inputs.get('priority')
    if _is_present(priority) and priority not in _VALID_PRIORITY:
        return {'error': 'invalid priority'}
    due_state = inputs.get('due_state')
    if _is_present(due_state) and due_state not in _VALID_DUE_STATE:
        return {'error': 'invalid due_state'}
    sort = inputs.get('sort')
    if _is_present(sort) and sort not in _VALID_SORT:
        return {'error': 'invalid sort'}
    # page validation
    page_raw = inputs.get('page')
    page = 1
    if page_raw is not None and page_raw != '':
        if isinstance(page_raw, bool):
            return {'error': 'invalid page'}
        if isinstance(page_raw, int):
            page = page_raw
        elif isinstance(page_raw, str):
            try:
                page = int(page_raw.strip())
            except Exception:
                return {'error': 'invalid page'}
        else:
            return {'error': 'invalid page'}
        if page < 1:
            return {'error': 'invalid page'}
    elif page_raw == '':
        # empty string present -> treat as invalid if key exists with ''? 
        # Spec: include only non-empty; empty page is not int>=1.
        # To align with present/non-empty handling for other fields, treat '' as absent.
        page = 1
    # page_size validation
    page_size_raw = inputs.get('page_size')
    effective_page_size = 50
    if page_size_raw is not None and page_size_raw != '':
        if isinstance(page_size_raw, bool):
            return {'error': 'invalid page_size'}
        if isinstance(page_size_raw, int):
            effective_page_size = page_size_raw
        elif isinstance(page_size_raw, str):
            try:
                effective_page_size = int(page_size_raw.strip())
            except Exception:
                return {'error': 'invalid page_size'}
        else:
            return {'error': 'invalid page_size'}
        if effective_page_size < 1:
            return {'error': 'invalid page_size'}
    # Build args
    effective_sort = sort if _is_present(sort) else 'updated_desc'
    args = {'page': page, 'page_size': effective_page_size, 'sort': effective_sort}
    q = inputs.get('q')
    if _is_present(q):
        args['q'] = q
    if _is_present(status):
        args['status'] = status
    if _is_present(priority):
        args['priority'] = priority
    if _is_present(due_state):
        args['due_state'] = due_state
    tag_json_substr = inputs.get('tag_json_substr')
    if not _is_present(tag_json_substr):
        tag_json_substr = inputs.get('tag')
    if _is_present(tag_json_substr):
        args['tag_json_substr'] = tag_json_substr
    # Downstream call
    try:
        result = transport['call_db']('db/tasks', 'list_tasks', args)
    except Exception as e:
        return {'error': str(e)}
    if isinstance(result, list):
        source = {'items': result}
    elif isinstance(result, dict):
        if result.get('error') not in (None, ''):
            return {'error': str(result.get('error'))}
        source = result
        if 'items' not in result:
            for _k in ('data', 'result', 'payload', 'paginated'):
                _nested = result.get(_k)
                if isinstance(_nested, dict) and any(_kk in _nested for _kk in ('items', 'page', 'page_size', 'pages', 'total')):
                    source = _nested
                    break
        if source.get('error') not in (None, ''):
            return {'error': str(source.get('error'))}
    else:
        return {'error': str(result) if result else 'db/tasks list_tasks failed'}
    items = source.get('items') if isinstance(source.get('items'), list) else []
    _pg = source.get('page')
    page_out = _pg if isinstance(_pg, int) and not isinstance(_pg, bool) and _pg >= 1 else page
    _ps = source.get('page_size')
    page_size_out = _ps if isinstance(_ps, int) and not isinstance(_ps, bool) and _ps >= 1 else effective_page_size
    _total = source.get('total')
    total_out = _total if isinstance(_total, int) and not isinstance(_total, bool) and _total >= 0 else len(items)
    _pages = source.get('pages')
    if isinstance(_pages, int) and not isinstance(_pages, bool) and _pages >= 1:
        pages_out = _pages
    elif page_size_out >= 1 and total_out > 0:
        pages_out = (total_out + page_size_out - 1) // page_size_out
    else:
        pages_out = 1
    if pages_out < 1:
        pages_out = 1
    return {'items': items, 'page': page_out, 'page_size': page_size_out, 'pages': pages_out, 'total': total_out}


ROUTES = {'list_tasks': _list_tasks}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action') or 'list_tasks'
    handler = ROUTES.get(action)
    if handler is None:
        return {'error': 'unknown action'}
    return handler(inputs, transport)
