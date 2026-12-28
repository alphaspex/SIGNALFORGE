import json
from datetime import datetime, timezone

ROUTES = ["export_all"]
OUTBOUND_BRIDGES = ['db/agent_profiles:list_all', 'db/tasks:list_all', 'db/run_events:list_all', 'db/notes:list_all', 'db/artifacts:list_all', 'db/settings:get_all']
ALLOWED_CALLERS = ['frontend']
RULES = {"export_all": "passcode auth at bridge; no input validation needed; no env vars; no assets"}


def _call_db(transport, target, action):
    try:
        result = transport['call_db'](target, action, {})
    except Exception:
        return {}
    if not isinstance(result, dict):
        return {}
    return result


def _items(result):
    items = result.get('items') if isinstance(result, dict) else None
    if isinstance(items, list):
        return items
    return []


def _normalize_tags(item):
    if 'tags' in item:
        value = item.get('tags')
        if isinstance(value, list):
            return list(value)
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except Exception:
                return []
            if isinstance(parsed, list):
                return parsed
            return []
        # tags present but neither list nor str: fall through to tags_json if present
        if 'tags_json' not in item:
            return []
    if 'tags_json' in item:
        value = item.get('tags_json')
        if isinstance(value, list):
            return list(value)
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except Exception:
                return []
            if isinstance(parsed, list):
                return parsed
            return []
        return []
    return []


def _export_all(transport):
    try:
        profiles_result = transport['call_db']('db/agent_profiles','list_all',{})
    except Exception:
        profiles_result = {}
    if not isinstance(profiles_result, dict):
        profiles_result = {}
    try:
        tasks_result = transport['call_db']('db/tasks','list_all',{})
    except Exception:
        tasks_result = {}
    if not isinstance(tasks_result, dict):
        tasks_result = {}
    try:
        run_events_result = transport['call_db']('db/run_events','list_all',{})
    except Exception:
        run_events_result = {}
    if not isinstance(run_events_result, dict):
        run_events_result = {}
    try:
        notes_result = transport['call_db']('db/notes','list_all',{})
    except Exception:
        notes_result = {}
    if not isinstance(notes_result, dict):
        notes_result = {}
    try:
        artifacts_result = transport['call_db']('db/artifacts','list_all',{})
    except Exception:
        artifacts_result = {}
    if not isinstance(artifacts_result, dict):
        artifacts_result = {}
    try:
        settings_result = transport['call_db']('db/settings','get_all',{})
    except Exception:
        settings_result = {}
    if not isinstance(settings_result, dict):
        settings_result = {}

    profile_items = _items(profiles_result)
    if profile_items and isinstance(profile_items[0], dict):
        profile = dict(profile_items[0])
    else:
        profile = {'id': None, 'name': '', 'description': '', 'created_at': None}

    tasks = []
    for item in _items(tasks_result):
        if not isinstance(item, dict):
            continue
        copied = dict(item)
        copied['tags'] = _normalize_tags(item)
        copied.pop('tags_json', None)
        tasks.append(copied)

    run_events = []
    for item in _items(run_events_result):
        if isinstance(item, dict):
            run_events.append(dict(item))
        else:
            run_events.append(item)

    notes = []
    for item in _items(notes_result):
        if not isinstance(item, dict):
            continue
        copied = dict(item)
        copied['tags'] = _normalize_tags(item)
        copied.pop('tags_json', None)
        if 'pinned_int' in item:
            copied['pinned'] = bool(item.get('pinned_int'))
        elif 'pinned' in item:
            copied['pinned'] = bool(item.get('pinned'))
        else:
            copied['pinned'] = False
        copied.pop('pinned_int', None)
        notes.append(copied)

    artifacts = []
    for item in _items(artifacts_result):
        if not isinstance(item, dict):
            continue
        copied = dict(item)
        if copied.get('text_content') is None:
            copied['text_content'] = ''
        artifacts.append(copied)

    settings_value = settings_result.get('settings') if isinstance(settings_result, dict) else None
    settings = settings_value if isinstance(settings_value, dict) else {}

    exported_at = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
    document = {'version': 1, 'exported_at': exported_at, 'profile': profile, 'tasks': tasks, 'run_events': run_events, 'notes': notes, 'artifacts': artifacts, 'settings': settings}

    try:
        serialized = json.dumps(document, ensure_ascii=False, default=str).encode('utf-8')
    except Exception:
        serialized = b''
    if len(serialized) > 52428800:
        return {'status_code': 400, 'error': 'export too large'}
    return {'status_code': 200, **document}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    if action is None or action == 'export_all':
        return _export_all(transport)
    return {'status_code': 400, 'error': 'unknown action'}
