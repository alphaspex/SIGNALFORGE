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
            [],
            {'page': 'int', 'page_size': 'int', 'pinned_int': 'pinned_int 0/1 int', 'q': 'str', 'tag': 'str'},
        ),
        'search_notes': (['q'], {'q': 'str', 'limit': 'int'}),
        'create_note': (
            ['created_at'],
            {'title': 'str', 'body': 'str', 'tags': 'str', 'pinned_int': 'pinned_int 0/1 int', 'created_at': 'str', 'updated_at': 'str'},
        ),
        'insert_with_id': (
            ['id', 'created_at'],
            {'id': 'int', 'title': 'str', 'body': 'str', 'tags': 'str', 'pinned_int': 'pinned_int 0/1 int', 'created_at': 'str'},
        ),
        'update_note': (
            ['id'],
            {'id': 'int', 'title': 'str', 'body': 'str', 'tags': 'str', 'pinned_int': 'pinned_int 0/1 int'},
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
            if _t == 'pinned_int 0/1 int' and (not _is_int(_v) or _v not in (0, 1)):
                return (False, 'pinned_int must be an integer 0 or 1')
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


def tags_string(inputs, transport):
    _ok, _msg = _validate_common(inputs, transport)
    if not _ok:
        return (False, _msg)
    if isinstance(inputs, dict) and 'tags' in inputs:
        if not isinstance(inputs['tags'], str):
            return (False, 'tags must be a string')
    return (True, '')


RULES = [
    {'action': 'count_notes', 'required': [], 'optional': {}, 'outputs': {'count': 'int'}, 'fn': '_validate_common'},
    {'action': 'list_all', 'required': [], 'optional': {}, 'outputs': {'items': 'list'}, 'fn': '_validate_common'},
    {'action': 'clear_all', 'required': [], 'optional': {}, 'outputs': {'cleared': 'int'}, 'fn': '_validate_common'},
    {'action': 'get_note', 'required': ['id'], 'optional': {'id': 'int'}, 'outputs': {'note': 'dict'}, 'fn': '_validate_common'},
    {'action': 'delete_note', 'required': ['id'], 'optional': {'id': 'int'}, 'outputs': {'deleted': 'bool'}, 'fn': '_validate_common'},
    {'action': 'list_notes', 'required': [], 'optional': {'page': 'int', 'page_size': 'int', 'pinned_int': 'pinned_int 0/1 int', 'q': 'str', 'tag': 'str'}, 'outputs': {'items': 'list', 'total': 'int', 'page': 'int', 'page_size': 'int', 'pages': 'int'}, 'fn': '_validate_common'},
    {'action': 'search_notes', 'required': ['q'], 'optional': {'q': 'str', 'limit': 'int'}, 'outputs': {'items': 'list'}, 'fn': '_validate_common'},
    {'action': 'create_note', 'required': ['created_at'], 'optional': {'title': 'str', 'body': 'str', 'tags': 'str', 'pinned_int': 'pinned_int 0/1 int', 'created_at': 'str', 'updated_at': 'str'}, 'outputs': {'note': 'dict'}, 'fn': '_validate_common'},
    {'action': 'insert_with_id', 'required': ['id', 'created_at'], 'optional': {'id': 'int', 'title': 'str', 'body': 'str', 'tags': 'str', 'pinned_int': 'pinned_int 0/1 int', 'created_at': 'str'}, 'outputs': {'note': 'dict'}, 'fn': '_validate_common'},
    {'action': 'update_note', 'required': ['id'], 'optional': {'id': 'int', 'title': 'str', 'body': 'str', 'tags': 'str', 'pinned_int': 'pinned_int 0/1 int'}, 'outputs': {'note': 'dict'}, 'fn': '_validate_common'},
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
