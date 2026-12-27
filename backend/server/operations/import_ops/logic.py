import json
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [
    'db/agent_profiles:clear_all',
    'db/agent_profiles:insert_with_id',
    'db/agent_profiles:ensure_default',
    'db/tasks:clear_all',
    'db/tasks:insert_with_id',
    'db/run_events:clear_all',
    'db/run_events:insert_with_id',
    'db/notes:clear_all',
    'db/notes:insert_with_id',
    'db/artifacts:clear_all',
    'db/artifacts:insert_with_id',
    'db/settings:clear_all',
    'db/settings:set_many',
    'db/settings:ensure_defaults',
]

ROUTES = {
    'preview_import': {'action': 'preview_import', 'inputs': {'document': 'dict'}},
    'import_document': {'action': 'import_document', 'inputs': {'document': 'dict'}},
}

RULES = [
    'document required dict else 400',
    'preview never mutates',
    'import validates before any clear',
    'clear order exactly: db/run_events, db/artifacts, db/notes, db/tasks, db/agent_profiles, db/settings',
    'preserve valid ids else auto-assign',
    'tags list->tags_json via json.dumps',
    'pinned bool->pinned_int',
    'artifact size recomputed utf-8 bytes',
]


def _is_int(v):
    return type(v) is int


def _is_valid_id(v):
    return type(v) is int and v > 0


def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _check_tags(prefix, row, errors):
    if 'tags' not in row:
        return
    tags = row.get('tags')
    if not isinstance(tags, list):
        errors.append(f"{prefix}.tags: must be a list of strings")
        return
    if len(tags) > 20:
        errors.append(f"{prefix}.tags: must have at most 20 tags")
    for j, t in enumerate(tags):
        if not isinstance(t, str) or not (1 <= len(t) <= 50):
            errors.append(f"{prefix}.tags[{j}]: must be a string of 1-50 characters")


def _check_ts(prefix, row, field, errors, allow_none):
    if field not in row:
        return
    v = row.get(field)
    if allow_none and v is None:
        return
    if not isinstance(v, str):
        errors.append(f"{prefix}.{field}: must be a string")


def _check_id(prefix, row, errors):
    if 'id' in row and not _is_valid_id(row.get('id')):
        errors.append(f"{prefix}.id: must be an integer > 0")


def _check_required_string(prefix, row, field, max_len, errors):
    v = row.get(field)
    if not isinstance(v, str) or v.strip() == '':
        errors.append(f"{prefix}.{field}: is required and must be a non-empty string")
    elif len(v) > max_len:
        errors.append(f"{prefix}.{field}: must be at most {max_len} characters")


def validate(document):
    errors = []
    counts = {}
    arrays = {}
    for key in ('tasks', 'run_events', 'notes', 'artifacts'):
        v = document.get(key) if isinstance(document, dict) else None
        if isinstance(v, list):
            counts[key] = len(v)
            arrays[key] = v
        else:
            counts[key] = 0
            arrays[key] = []
            errors.append(f"{key}: must be present and a list")
    # version
    version = document.get('version') if isinstance(document, dict) else None
    if not (type(version) is int and version == 1):
        errors.append("version: must be integer 1")
    # count limits
    limits = {'tasks': 5000, 'run_events': 50000, 'notes': 2000, 'artifacts': 2000}
    for key, lim in limits.items():
        if counts[key] > lim:
            errors.append(f"{key}: must have at most {lim} items")
    # profile
    if isinstance(document, dict) and 'profile' in document and document.get('profile') is not None:
        profile = document.get('profile')
        if not isinstance(profile, dict):
            errors.append("profile: must be a dict")
        else:
            _check_required_string('profile', profile, 'name', 100, errors)
            if 'description' in profile:
                d = profile.get('description')
                if not isinstance(d, str):
                    errors.append("profile.description: must be a string")
                elif len(d) > 500:
                    errors.append("profile.description: must be at most 500 characters")
            _check_id('profile', profile, errors)
            _check_ts('profile', profile, 'created_at', errors, allow_none=False)
    # settings
    if isinstance(document, dict) and 'settings' in document and document.get('settings') is not None:
        if not isinstance(document.get('settings'), dict):
            errors.append("settings: must be a dict")
    # tasks
    for i, row in enumerate(arrays['tasks']):
        prefix = f"tasks[{i}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: must be a dict")
            continue
        _check_required_string(prefix, row, 'title', 200, errors)
        if 'description' in row:
            d = row.get('description')
            if not isinstance(d, str):
                errors.append(f"{prefix}.description: must be a string")
            elif len(d) > 5000:
                errors.append(f"{prefix}.description: must be at most 5000 characters")
        if 'status' in row:
            if row.get('status') not in ('todo', 'in_progress', 'blocked', 'done'):
                errors.append(f"{prefix}.status: must be one of todo, in_progress, blocked, done")
        if 'priority' in row:
            if row.get('priority') not in ('low', 'medium', 'high', 'urgent'):
                errors.append(f"{prefix}.priority: must be one of low, medium, high, urgent")
        _check_tags(prefix, row, errors)
        for f in ('due_at', 'created_at', 'updated_at'):
            _check_ts(prefix, row, f, errors, allow_none=True)
        _check_id(prefix, row, errors)
    # notes
    for i, row in enumerate(arrays['notes']):
        prefix = f"notes[{i}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: must be a dict")
            continue
        _check_required_string(prefix, row, 'title', 200, errors)
        if 'body' in row:
            b = row.get('body')
            if not isinstance(b, str):
                errors.append(f"{prefix}.body: must be a string")
            elif len(b) > 20000:
                errors.append(f"{prefix}.body: must be at most 20000 characters")
        _check_tags(prefix, row, errors)
        if 'pinned' in row and type(row.get('pinned')) is not bool:
            errors.append(f"{prefix}.pinned: must be a boolean")
        for f in ('created_at', 'updated_at'):
            _check_ts(prefix, row, f, errors, allow_none=False)
        _check_id(prefix, row, errors)
    # run_events
    for i, row in enumerate(arrays['run_events']):
        prefix = f"run_events[{i}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: must be a dict")
            continue
        if not _is_valid_id(row.get('task_id')):
            errors.append(f"{prefix}.task_id: is required and must be an integer > 0")
        _check_required_string(prefix, row, 'type', 50, errors)
        if 'severity' in row:
            if row.get('severity') not in ('info', 'warning', 'error', 'success'):
                errors.append(f"{prefix}.severity: must be one of info, warning, error, success")
        if 'content' not in row or not isinstance(row.get('content'), str):
            errors.append(f"{prefix}.content: is required and must be a string")
        elif len(row.get('content')) > 5000:
            errors.append(f"{prefix}.content: must be at most 5000 characters")
        _check_ts(prefix, row, 'created_at', errors, allow_none=False)
        _check_id(prefix, row, errors)
    # artifacts
    for i, row in enumerate(arrays['artifacts']):
        prefix = f"artifacts[{i}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix}: must be a dict")
            continue
        _check_required_string(prefix, row, 'name', 200, errors)
        if 'media_type' in row:
            m = row.get('media_type')
            if not isinstance(m, str):
                errors.append(f"{prefix}.media_type: must be a string")
            elif len(m) > 100:
                errors.append(f"{prefix}.media_type: must be at most 100 characters")
        if 'text_content' in row:
            tc = row.get('text_content')
            if not isinstance(tc, str):
                errors.append(f"{prefix}.text_content: must be a string")
            elif len(tc.encode('utf-8')) > 1048576:
                errors.append(f"{prefix}.text_content: must be at most 1048576 bytes")
        if 'task_id' in row:
            tid = row.get('task_id')
            if tid is not None and not _is_valid_id(tid):
                errors.append(f"{prefix}.task_id: must be null or an integer > 0")
        _check_ts(prefix, row, 'created_at', errors, allow_none=False)
        _check_id(prefix, row, errors)
        if 'size_bytes' in row:
            sb = row.get('size_bytes')
            if type(sb) is not int or sb < 0:
                errors.append(f"{prefix}.size_bytes: must be an integer >= 0")
    # FK
    task_ids = set()
    for row in arrays['tasks']:
        if isinstance(row, dict) and _is_valid_id(row.get('id')):
            task_ids.add(row.get('id'))
    for i, row in enumerate(arrays['run_events']):
        if isinstance(row, dict) and type(row.get('task_id')) is int:
            if row.get('task_id') not in task_ids:
                errors.append(f"run_events[{i}].task_id: does not reference an existing task")
    for i, row in enumerate(arrays['artifacts']):
        if isinstance(row, dict) and row.get('task_id') is not None and type(row.get('task_id')) is int:
            if row.get('task_id') not in task_ids:
                errors.append(f"artifacts[{i}].task_id: does not reference an existing task")
    return {'valid': len(errors) == 0, 'errors': errors, 'counts': counts}


def _assign_ids(rows):
    valid_ids = []
    for r in rows:
        if isinstance(r, dict) and _is_valid_id(r.get('id')):
            valid_ids.append(r.get('id'))
    next_id = (max(valid_ids) if valid_ids else 0) + 1
    seen = set()
    finals = []
    for r in rows:
        rid = r.get('id') if isinstance(r, dict) else None
        if _is_valid_id(rid) and rid not in seen:
            finals.append(rid)
            seen.add(rid)
        else:
            while next_id in seen:
                next_id += 1
            finals.append(next_id)
            seen.add(next_id)
            next_id += 1
    return finals


def _preview_import(document):
    result = validate(document)
    return {'status_code': 200, 'valid': result['valid'], 'errors': result['errors'], 'counts': result['counts']}


def _import_document(document, transport):
    result = validate(document)
    errors = result['errors']
    counts = result['counts']
    if not result['valid']:
        return {'status_code': 400, 'error': '; '.join(errors), 'errors': errors, 'valid': False, 'counts': counts}
    call_db = transport['call_db']
    # 1 clear_all exact order
    for target in ('db/run_events', 'db/artifacts', 'db/notes', 'db/tasks', 'db/agent_profiles', 'db/settings'):
        call_db(target, 'clear_all', {})
    now_iso = _now_iso()
    # profile
    profile = document.get('profile') if isinstance(document, dict) else None
    if isinstance(profile, dict) and profile.get('name'):
        pid = profile.get('id') if _is_valid_id(profile.get('id')) else 1
        call_db('db/agent_profiles', 'insert_with_id', {'id': pid, 'name': profile.get('name'), 'description': profile.get('description') or '', 'created_at': profile.get('created_at') if isinstance(profile.get('created_at'), str) else now_iso})
    else:
        call_db('db/agent_profiles', 'ensure_default', {'created_at': now_iso})
    tasks = document.get('tasks') if isinstance(document.get('tasks'), list) else []
    run_events = document.get('run_events') if isinstance(document.get('run_events'), list) else []
    notes = document.get('notes') if isinstance(document.get('notes'), list) else []
    artifacts = document.get('artifacts') if isinstance(document.get('artifacts'), list) else []
    task_finals = _assign_ids(tasks)
    task_id_map = {}
    for row, final in zip(tasks, task_finals):
        if isinstance(row, dict) and _is_valid_id(row.get('id')) and row.get('id') not in task_id_map:
            task_id_map[row.get('id')] = final
    run_finals = _assign_ids(run_events)
    note_finals = _assign_ids(notes)
    artifact_finals = _assign_ids(artifacts)
    # tasks
    for row, final in zip(tasks, task_finals):
        created = row.get('created_at') if isinstance(row.get('created_at'), str) else now_iso
        updated = row.get('updated_at') if isinstance(row.get('updated_at'), str) else (row.get('created_at') if isinstance(row.get('created_at'), str) else now_iso)
        call_db('db/tasks', 'insert_with_id', {'id': final, 'title': row.get('title'), 'description': row.get('description') or '', 'status': row.get('status') or 'todo', 'priority': row.get('priority') or 'medium', 'tags_json': json.dumps(row.get('tags') if isinstance(row.get('tags'), list) else []), 'due_at': row.get('due_at') if isinstance(row.get('due_at'), str) else None, 'created_at': created, 'updated_at': updated})
    # run_events
    for row, final in zip(run_events, run_finals):
        tid = row.get('task_id')
        call_db('db/run_events', 'insert_with_id', {'id': final, 'task_id': task_id_map.get(tid, tid), 'type': row.get('type'), 'severity': row.get('severity') or 'info', 'content': row.get('content') or '', 'created_at': row.get('created_at') if isinstance(row.get('created_at'), str) else now_iso})
    # notes
    for row, final in zip(notes, note_finals):
        created = row.get('created_at') if isinstance(row.get('created_at'), str) else now_iso
        updated = row.get('updated_at') if isinstance(row.get('updated_at'), str) else (row.get('created_at') if isinstance(row.get('created_at'), str) else now_iso)
        call_db('db/notes', 'insert_with_id', {'id': final, 'title': row.get('title'), 'body': row.get('body') or '', 'tags_json': json.dumps(row.get('tags') if isinstance(row.get('tags'), list) else []), 'pinned_int': 1 if row.get('pinned') is True else 0, 'created_at': created, 'updated_at': updated})
    # artifacts
    for row, final in zip(artifacts, artifact_finals):
        tid = row.get('task_id')
        mapped_tid = task_id_map.get(tid, tid) if (type(tid) is int) else None
        tc = row.get('text_content') or ''
        call_db('db/artifacts', 'insert_with_id', {'id': final, 'task_id': mapped_tid, 'name': row.get('name'), 'media_type': row.get('media_type') or '', 'text_content': tc, 'size_bytes': len(tc.encode('utf-8')), 'created_at': row.get('created_at') if isinstance(row.get('created_at'), str) else now_iso})
    # settings
    call_db('db/settings', 'ensure_defaults', {})
    settings = document.get('settings')
    filtered = {}
    if isinstance(settings, dict):
        if settings.get('theme') in ('light', 'dark', 'system'):
            filtered['theme'] = settings.get('theme')
        if settings.get('density') in ('comfortable', 'compact', 'cozy'):
            filtered['density'] = settings.get('density')
    if filtered:
        call_db('db/settings', 'set_many', {'settings': filtered})
    return {'status_code': 200, 'valid': True, 'errors': [], 'counts': counts}


def handle(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    action = transport.get('action') or inputs.get('action')
    document = inputs.get('document')
    if not isinstance(document, dict):
        return {'status_code': 400, 'error': 'document is required', 'errors': ['document is required'], 'valid': False, 'counts': {'tasks': 0, 'run_events': 0, 'notes': 0, 'artifacts': 0}}
    if action == 'preview_import':
        return _preview_import(document)
    if action == 'import_document':
        return _import_document(document, transport)
    return {'status_code': 400, 'error': 'unknown action', 'errors': ['unknown action'], 'valid': False, 'counts': {'tasks': 0, 'run_events': 0, 'notes': 0, 'artifacts': 0}}
