from datetime import datetime, timezone, timedelta

ROUTES = {'get_dashboard': {'auth': 'passcode', 'inputs': {}, 'outputs': 'dict'}}
OUTBOUND_BRIDGES = {'db/tasks': ['count_tasks', 'count_by_status', 'list_tasks'], 'db/run_events': ['count_since', 'list_recent'], 'db/notes': ['count_notes'], 'db/artifacts': ['count_artifacts', 'storage_bytes']}
ALLOWED_CALLERS = ['frontend']
RULES = {'get_dashboard': {'auth': 'passcode', 'inputs': {}, 'outputs': 'dict'}}
OUTPUTS = {'get_dashboard': 'dict'}


def _to_int(value, default=0):
    try:
        if value is None:
            return default
        if isinstance(value, bool):
            return int(value)
        return int(value)
    except Exception:
        try:
            return int(float(value))
        except Exception:
            return default


def _call_db(transport, service, action, args):
    try:
        if not isinstance(transport, dict):
            return None
        fn = transport.get('call_db')
        if not callable(fn):
            return None
        return fn(service, action, args)
    except Exception:
        return None


def _extract_count(result, *keys):
    if result is None:
        return None
    if isinstance(result, (int, float)) and not isinstance(result, bool):
        return _to_int(result, 0)
    if isinstance(result, dict):
        for k in keys:
            if k in result and result.get(k) is not None:
                return _to_int(result.get(k), 0)
        counts = result.get('counts')
        if isinstance(counts, dict):
            for k in keys:
                if k in counts and counts.get(k) is not None:
                    return _to_int(counts.get(k), 0)
    return None


def _status_counts(result):
    out = {}
    if not isinstance(result, dict):
        return out
    candidates = []
    if isinstance(result.get('counts'), dict):
        candidates.append(result.get('counts'))
    if isinstance(result.get('by_status'), dict):
        candidates.append(result.get('by_status'))
    if isinstance(result.get('status_counts'), dict):
        candidates.append(result.get('status_counts'))
    candidates.append(result)
    for cand in candidates:
        if not isinstance(cand, dict):
            continue
        for k, v in cand.items():
            if isinstance(k, str) and isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k.lower()] = _to_int(v, 0)
        if out:
            break
    if not out and isinstance(result.get('items'), list):
        for it in result.get('items'):
            if isinstance(it, dict) and it.get('status') is not None:
                out[str(it.get('status')).lower()] = _to_int(it.get('count', it.get('total', 0)), 0)
    return out


def handle(inputs, transport):
    try:
        action = None
        if isinstance(transport, dict):
            action = transport.get('action')
        if not action and isinstance(inputs, dict):
            action = inputs.get('action')
        if action != 'get_dashboard':
            return {'error': 'unknown_action'}
        now = datetime.now(timezone.utc)
        today_str = now.strftime('%Y-%m-%d')
        since_24h_iso = (now - timedelta(hours=24)).isoformat().replace('+00:00', 'Z')
        epoch_iso = '1970-01-01T00:00:00Z'
        status_counts = _status_counts(_call_db(transport, 'db/tasks', 'count_by_status', {}))
        in_progress = status_counts.get('in_progress', 0)
        blocked = status_counts.get('blocked', 0)
        if 'open_tasks' in status_counts:
            open_tasks = status_counts.get('open_tasks', 0)
        elif 'open' in status_counts:
            open_tasks = status_counts.get('open', 0)
        elif status_counts:
            open_tasks = sum(v for k, v in status_counts.items() if k not in {'done', 'completed', 'cancelled', 'canceled', 'archived'})
        else:
            open_tasks = 0
        tasks_count = _extract_count(_call_db(transport, 'db/tasks', 'count_tasks', {}), 'count', 'total', 'tasks') or 0
        list_res = _call_db(transport, 'db/tasks', 'list_tasks', {'page': 1, 'page_size': 50})
        items = []
        if isinstance(list_res, dict):
            if isinstance(list_res.get('items'), list):
                items = list_res.get('items')
            elif isinstance(list_res.get('tasks'), list):
                items = list_res.get('tasks')
        elif isinstance(list_res, list):
            items = list_res
        if 'completed_today' in status_counts:
            completed_today = status_counts.get('completed_today', 0)
        else:
            completed_today = 0
            for t in items:
                if isinstance(t, dict) and isinstance(t.get('status'), str) and t.get('status').lower() in {'done', 'completed'} and isinstance(t.get('updated_at'), str) and t.get('updated_at').startswith(today_str):
                    completed_today += 1
        task_queue = []
        task_map = {}
        for t in items:
            if not isinstance(t, dict):
                continue
            if isinstance(t.get('status'), str) and t.get('status').lower() in ('done', 'cancelled'):
                continue
            projected = {'id': t.get('id'), 'title': t.get('title'), 'status': t.get('status'), 'priority': t.get('priority'), 'updated_at': t.get('updated_at')}
            task_queue.append(projected)
            if projected.get('id') is not None:
                task_map[projected.get('id')] = projected.get('title')
            if len(task_queue) >= 50:
                break
        recent_run_events_24h = _extract_count(_call_db(transport, 'db/run_events', 'count_since', {'since_iso': since_24h_iso}), 'count', 'recent_run_events_24h', 'total') or 0
        run_events_count = _extract_count(_call_db(transport, 'db/run_events', 'count_since', {'since_iso': epoch_iso}), 'count', 'run_events', 'total', 'recent_run_events_24h') or 0
        recent_res = _call_db(transport, 'db/run_events', 'list_recent', {'limit': 20})
        recent_items = []
        if isinstance(recent_res, dict):
            if isinstance(recent_res.get('items'), list):
                recent_items = recent_res.get('items')
            elif isinstance(recent_res.get('run_events'), list):
                recent_items = recent_res.get('run_events')
        elif isinstance(recent_res, list):
            recent_items = recent_res
        recent_activity = []
        for it in recent_items[:20]:
            if not isinstance(it, dict):
                continue
            item = dict(it)
            if item.get('task_title') is None:
                item['task_title'] = task_map.get(item.get('task_id'))
            recent_activity.append(item)
            if len(recent_activity) >= 20:
                break
        notes_count = _extract_count(_call_db(transport, 'db/notes', 'count_notes', {}), 'count', 'total', 'notes') or 0
        artifacts_count = _extract_count(_call_db(transport, 'db/artifacts', 'count_artifacts', {}), 'count', 'total', 'artifacts') or 0
        storage_bytes = _extract_count(_call_db(transport, 'db/artifacts', 'storage_bytes', {}), 'storage_bytes', 'bytes', 'total_bytes', 'count', 'total') or 0
        return {'get_dashboard': {'metrics': {'open_tasks': _to_int(open_tasks, 0), 'in_progress': _to_int(in_progress, 0), 'blocked': _to_int(blocked, 0), 'completed_today': _to_int(completed_today, 0), 'recent_run_events_24h': _to_int(recent_run_events_24h, 0), 'storage_bytes': _to_int(storage_bytes, 0), 'counts': {'tasks': _to_int(tasks_count, 0), 'run_events': _to_int(run_events_count, 0), 'notes': _to_int(notes_count, 0), 'artifacts': _to_int(artifacts_count, 0)}}, 'recent_activity': recent_activity, 'task_queue': task_queue}}
    except Exception:
        return {'get_dashboard': {'metrics': {'open_tasks': 0, 'in_progress': 0, 'blocked': 0, 'completed_today': 0, 'recent_run_events_24h': 0, 'storage_bytes': 0, 'counts': {'tasks': 0, 'run_events': 0, 'notes': 0, 'artifacts': 0}}, 'task_queue': [], 'recent_activity': []}}
