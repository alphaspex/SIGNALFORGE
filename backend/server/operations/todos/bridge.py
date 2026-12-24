import os

PORT = os.environ.get('PORT')

CORS_HEADERS = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET, POST, PATCH, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
}

CORS = {
    'allow_origin': '*',
    'allow_methods': ['GET', 'POST', 'PATCH', 'DELETE', 'OPTIONS'],
    'allow_headers': ['Content-Type'],
    'handle_preflight': True,
}


def _source(inputs):
    merged = {}
    if isinstance(inputs, dict):
        for key in ('payload', 'body', 'data', 'params', 'path_params'):
            val = inputs.get(key)
            if isinstance(val, dict):
                merged.update(val)
        merged.update(inputs)
        body = inputs.get('body')
        if isinstance(body, str):
            try:
                import json as _json
                parsed = _json.loads(body)
                if isinstance(parsed, dict):
                    merged.update(parsed)
            except Exception:
                merged['_invalid_json'] = True
    return merged


def _parse_id(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, float):
        if value.is_integer() and value > 0:
            return int(value)
        return None
    if isinstance(value, str):
        s = value.strip()
        if s.isdigit():
            iv = int(s)
            return iv if iv > 0 else None
        return None
    return None


def _extract_id(inputs, src):
    if isinstance(inputs, dict) and isinstance(inputs.get('path_params'), dict) and 'id' in inputs['path_params']:
        return inputs['path_params']['id']
    return src.get('id')


def validate_list_todos(inputs, transport):
    return (True, '')


def validate_health(inputs, transport):
    return (True, '')


def validate_create_todo(inputs, transport):
    src = _source(inputs)
    if src.get('_invalid_json'):
        return (False, 'invalid JSON')
    if 'title' not in src or src.get('title') is None:
        return (False, 'title is required')
    title_raw = src.get('title')
    if not isinstance(title_raw, str):
        return (False, 'title must be a string')
    title = title_raw.strip()
    if len(title) < 1 or len(title) > 100:
        return (False, 'title must be 1-100 characters')
    return (True, '')


def validate_update_todo(inputs, transport):
    src = _source(inputs)
    todo_id = _parse_id(_extract_id(inputs, src))
    if todo_id is None:
        return (False, 'todo not found')
    if 'done' not in src:
        return (False, 'done is required')
    if type(src.get('done')) is not bool:
        return (False, 'done must be a boolean')
    return (True, '')


def validate_delete_todo(inputs, transport):
    src = _source(inputs)
    todo_id = _parse_id(_extract_id(inputs, src))
    if todo_id is None:
        return (False, 'todo not found')
    return (True, '')


def handle_cors_preflight(inputs, transport):
    return (True, '')


ROUTES = [
    {'path': '/api/todos', 'method': 'GET', 'route_id': 'list_todos', 'action': 'list_todos', 'auth': 'none', 'rules': [{'fn': 'validate_list_todos'}]},
    {'path': '/api/todos', 'method': 'POST', 'route_id': 'create_todo', 'action': 'create_todo', 'auth': 'none', 'rules': [{'fn': 'validate_create_todo'}]},
    {'path': '/api/todos/:id', 'method': 'PATCH', 'route_id': 'update_todo', 'action': 'update_todo', 'auth': 'none', 'rules': [{'fn': 'validate_update_todo'}]},
    {'path': '/api/todos/:id', 'method': 'DELETE', 'route_id': 'delete_todo', 'action': 'delete_todo', 'auth': 'none', 'rules': [{'fn': 'validate_delete_todo'}]},
    {'path': '/health', 'method': 'GET', 'route_id': 'health', 'action': 'health', 'auth': 'none', 'rules': [{'fn': 'validate_health'}]},
]

OUTBOUND_BRIDGES = ['db/todos']

RULES = [
    {'action': 'list_todos', 'fn': 'validate_list_todos'},
    {'action': 'create_todo', 'fn': 'validate_create_todo'},
    {'action': 'update_todo', 'fn': 'validate_update_todo'},
    {'action': 'delete_todo', 'fn': 'validate_delete_todo'},
    {'action': 'health', 'fn': 'validate_health'},
    {'fn': 'handle_cors_preflight'},
]
