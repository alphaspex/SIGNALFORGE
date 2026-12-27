import json

FEEDS = 'db/notes'
ALLOWED_CALLERS = ["operations/dashboard_ops", "operations/export_ops", "operations/import_ops", "operations/note_detail_ops", "operations/note_list_ops", "operations/note_write_ops", "operations/reset_ops", "operations/search_ops"]
OUTBOUND_BRIDGES = []
ROUTES = []


def _extract_action(inputs, transport):
    if isinstance(inputs, dict):
        for _k in ('action', 'route_id', '_action'):
            _v = inputs.get(_k)
            if isinstance(_v, str) and _v:
                return _v
    if isinstance(transport, dict):
        for _k in ('action', 'route_id', '_action'):
            _v = transport.get(_k)
            if isinstance(_v, str) and _v:
                return _v
    return None


def _is_int(_v):
    return isinstance(_v, int) and not isinstance(_v, bool)


def _validate_common(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be an object')
    action = _extract_action(inputs, transport)
    specs = {
        'count_notes': ([], {}),
        'list_all': ([], {}),
        'clear_all': ([], {}),
        'get_note': (['id'], {'id': 'int'}),
        'delete_note': (['id'], {'id': 'int'}),
        'list_notes': (
            ['page'],
            {'page': 'int', 'page_size': 'int', 'pinned_int': 'pinned', 'q': 'str', 'tag': 'str'},
        ),
        'search_notes': (['q'], {'q': 'str', 'limit': 'int'}),
        'create_note': (
            ['title', 'created_at'],
            {'title': 'str', 'created_at': 'str', 'body': 'str', 'tags_json': 'str', 'pinned_int': 'pinned'},
        ),
        'update_note': (
            ['id'],
            {'id': 'int', 'title': 'str', 'body': 'str', 'tags_json': 'str', 'pinned_int': 'pinned'},
        ),
        'insert_with_id': (
            ['id', 'title', 'body', 'tags_json', 'pinned_int', 'created_at'],
            {'id': 'int', 'title': 'str', 'body': 'str', 'tags_json': 'str', 'pinned_int': 'pinned', 'created_at': 'str'},
        ),
    }
    if action in specs:
        required, types = specs[action]
        for _f in required:
            if _f not in inputs:
                return (False, f'{action} requires {_f}')
        for _f, _t in types.items():
            if _f not in inputs:
                continue
            _v = inputs[_f]
            if _t == 'str' and not isinstance(_v, str):
                return (False, f'{_f} must be a string')
            if _t == 'int' and not _is_int(_v):
                return (False, f'{_f} must be an integer')
            if _t == 'pinned' and (not _is_int(_v) or _v not in (0, 1)):
                return (False, 'pinned_int must be an integer 0 or 1')
    else:
        if 'pinned_int' in inputs:
            _v = inputs['pinned_int']
            if not _is_int(_v) or _v not in (0, 1):
                return (False, 'pinned_int must be an integer 0 or 1')
        for _f in ('title', 'body', 'created_at', 'q', 'tag', 'tags_json'):
            if _f in inputs and not isinstance(inputs[_f], str):
                return (False, f'{_f} must be a string')
        for _f in ('id', 'page', 'page_size', 'limit'):
            if _f in inputs and not _is_int(inputs[_f]):
                return (False, f'{_f} must be an integer')
    if 'pinned_int' in inputs:
        _v = inputs['pinned_int']
        if not _is_int(_v) or _v not in (0, 1):
            return (False, 'pinned_int must be an integer 0 or 1')
    if 'tags_json' in inputs:
        _v = inputs['tags_json']
        if not isinstance(_v, str):
            return (False, 'tags_json must be a JSON-array string')
        try:
            _parsed = json.loads(_v)
        except Exception:
            return (False, 'tags_json must be a JSON-array string')
        if not isinstance(_parsed, list):
            return (False, 'tags_json must be a JSON-array string')
    return (True, '')


def pinned_db_int_ops_bool(inputs, transport):
    _ok, _msg = _validate_common(inputs, transport)
    if not _ok:
        return (False, _msg)
    if isinstance(inputs, dict) and 'pinned_int' in inputs:
        _v = inputs['pinned_int']
        if not _is_int(_v) or _v not in (0, 1):
            return (False, 'pinned_int must be a DB integer 0 or 1, never bool or string')
    return (True, '')


def tags_json_string(inputs, transport):
    _ok, _msg = _validate_common(inputs, transport)
    if not _ok:
        return (False, _msg)
    if isinstance(inputs, dict) and 'tags_json' in inputs:
        _v = inputs['tags_json']
        if not isinstance(_v, str):
            return (False, 'tags_json must be a JSON-array string')
        try:
            _parsed = json.loads(_v)
        except Exception:
            return (False, 'tags_json must parse as a JSON array')
        if not isinstance(_parsed, list):
            return (False, 'tags_json must parse as a JSON array')
    return (True, '')


RULES = [
    {'name': 'pinned_db_int_ops_bool', 'action': 'create_note', 'field': 'pinned_int', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'create_note', 'field': 'tags_json', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'get_note', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'get_note', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'update_note', 'field': 'pinned_int', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'update_note', 'field': 'tags_json', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'delete_note', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'delete_note', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'count_notes', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'count_notes', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'list_notes', 'field': 'pinned_int', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'list_notes', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'search_notes', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'search_notes', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'list_all', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'list_all', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'clear_all', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'clear_all', 'fn': 'tags_json_string'},
    {'name': 'pinned_db_int_ops_bool', 'action': 'insert_with_id', 'field': 'pinned_int', 'fn': 'pinned_db_int_ops_bool'},
    {'name': 'tags_json_string', 'action': 'insert_with_id', 'field': 'tags_json', 'fn': 'tags_json_string'},
]


import importlib.util as _ilu
import os as _os
_logic_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'logic.py')
_spec = _ilu.spec_from_file_location('_notes_logic', _logic_path)
_logic = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_logic)
_logic_handle = _logic.handle


def handle(inputs, transport):
    _ok, _msg = _validate_common(inputs, transport)
    if not _ok:
        return {'ok': False, 'error': _msg}
    _result = _logic_handle(inputs, transport)
    if isinstance(_result, tuple):
        if len(_result) == 2:
            _ok2, _msg2 = _result
            if _ok2:
                return {'ok': True}
            return {'ok': False, 'error': _msg2}
        return {'ok': False, 'error': 'invalid result'}
    if isinstance(_result, dict):
        return _result
    return {'ok': False, 'error': 'invalid result'}
