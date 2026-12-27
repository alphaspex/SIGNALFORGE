import json
import math

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/tasks', 'actions': ['list_tasks']}]

RULES = {
    'status': ['todo', 'in_progress', 'blocked', 'done'],
    'priority': ['low', 'medium', 'high', 'urgent', 'normal'],
    'due_state': ['overdue', 'today', 'upcoming', 'none'],
    'sort': ['updated_desc', 'created_desc', 'due_at_asc', 'priority'],
    'default_sort': 'updated_desc',
    'default_page': 1,
    'page_size': 50,
}

_VALID_STATUS = {'todo', 'in_progress', 'blocked', 'done'}
_VALID_PRIORITY = {'low', 'medium', 'high', 'urgent', 'normal'}
_VALID_DUE_STATE = {'overdue', 'today', 'upcoming', 'none'}
_VALID_SORT = {'updated_desc', 'created_desc', 'due_at_asc', 'priority'}


def _is_present(value):
    return value is not None and value != ''


def _parse_tags(item):
    if not isinstance(item, dict):
        return []
    raw = item.get('tags')
    if raw is None:
        raw = item.get('tags_json')
    if raw is None:
        return []
    if isinstance(raw, list):
        return list(raw)
    if isinstance(raw, str):
        if raw.strip() == '':
            return []
        try:
            parsed = json.loads(raw)
        except Exception:
            return []
        if isinstance(parsed, list):
            return parsed
        return []
    return []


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
    # Build args
    effective_sort = sort if _is_present(sort) else 'updated_desc'
    args = {'page': page, 'page_size': 50, 'sort': effective_sort}
    q = inputs.get('q')
    if _is_present(q):
        args['q'] = q
    if _is_present(status):
        args['status'] = status
    if _is_present(priority):
        args['priority'] = priority
    if _is_present(due_state):
        args['due_state'] = due_state
    tag = inputs.get('tag')
    if _is_present(tag):
        args['tag_json_substr'] = tag
    # Downstream call
    try:
        result = transport['call_db']('db/tasks', 'list_tasks', args)
    except Exception as e:
        return {'error': str(e)}
    if isinstance(result, dict) and 'error' in result and result.get('error') is not None:
        return {'error': str(result.get('error'))}
    if not isinstance(result, dict):
        return {'error': str(result)}
    raw_items = result.get('items')
    if not isinstance(raw_items, list):
        raw_items = []
    items = []
    for it in raw_items:
        if not isinstance(it, dict):
            it = {}
        description = it.get('description')
        if description is None:
            description = ''
        items.append({
            'id': it.get('id'),
            'title': it.get('title'),
            'description': description,
            'status': it.get('status'),
            'priority': it.get('priority'),
            'tags': _parse_tags(it),
            'due_at': it.get('due_at'),
            'created_at': it.get('created_at'),
            'updated_at': it.get('updated_at'),
        })
    total = result.get('total')
    if total is None:
        total = len(items)
    try:
        total = int(total)
    except Exception:
        total = len(items)
    page_out = result.get('page')
    if page_out is None:
        page_out = page
    try:
        page_out = int(page_out)
    except Exception:
        page_out = page
    page_size_out = result.get('page_size')
    if page_size_out is None:
        page_size_out = 50
    try:
        page_size_out = int(page_size_out)
    except Exception:
        page_size_out = 50
    pages = result.get('pages')
    if pages is None:
        pages = int(math.ceil(total / page_size_out)) if total and page_size_out else 0
    else:
        try:
            pages = int(pages)
        except Exception:
            pages = int(math.ceil(total / page_size_out)) if total and page_size_out else 0
    return {'items': items, 'page': page_out, 'page_size': page_size_out, 'pages': pages, 'total': total}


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
