from datetime import datetime, timezone, timedelta

ROUTES = {'get_dashboard': {'auth': 'passcode', 'inputs': {}, 'outputs': 'dict'}}
OUTBOUND_BRIDGES = {'db/tasks': ['metrics_for_dashboard', 'count_tasks', 'list_tasks', 'get_task'], 'db/run_events': ['list_recent', 'count_since'], 'db/notes': ['count_notes'], 'db/artifacts': ['count_artifacts', 'storage_bytes']}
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
        now_iso = now.isoformat().replace('+00:00', 'Z')
        start_of_day_iso = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat().replace('+00:00', 'Z')
        since_24h_iso = (now - timedelta(hours=24)).isoformat().replace('+00:00', 'Z')
        epoch_iso = '1970-01-01T00:00:00Z'
        open_tasks = 0
        in_progress = 0
        blocked = 0
        completed_today = 0
        metrics_counts = {}
        metrics = _call_db(transport, 'db/tasks', 'metrics_for_dashboard', {'now_iso': now_iso, 'start_of_day_iso': start_of_day_iso})
        metrics_ok = isinstance(metrics, dict) and any(k in metrics for k in ('open_tasks', 'in_progress', 'blocked', 'completed_today', 'counts'))
        if metrics_ok:
            open_tasks = _to_int(metrics.get('open_tasks'), 0)
            in_progress = _to_int(metrics.get('in_progress'), 0)
            blocked = _to_int(metrics.get('blocked'), 0)
            completed_today = _to_int(metrics.get('completed_today'), 0)
            if isinstance(metrics.get('counts'), dict):
                metrics_counts = metrics.get('counts')
        else:
            try:
                fallback = _call_db(transport, 'db/tasks', 'count_by_status', {})
            except Exception:
                fallback = None
            sc = _status_counts(fallback) if isinstance(fallback, dict) else {}
            if sc:
                in_progress = _to_int(sc.get('in_progress', sc.get('in progress', 0)), 0)
                blocked = _to_int(sc.get('blocked', 0), 0)
                open_tasks = 0
                for status, cnt in sc.items():
                    if status not in ('done', 'cancelled', 'canceled', 'completed'):
                        open_tasks += _to_int(cnt, 0)
                completed_today = 0
            else:
                open_tasks = 0
                in_progress = 0
                blocked = 0
                completed_today = 0
        count_tasks_res = _call_db(transport, 'db/tasks', 'count_tasks', {})
        tasks_count = _extract_count(count_tasks_res, 'count', 'total', 'tasks')
        if tasks_count is None:
            if isinstance(metrics_counts, dict) and metrics_counts.get('tasks') is not None:
                tasks_count = _to_int(metrics_counts.get('tasks'), 0)
            else:
                tasks_count = 0
        task_queue = []
        task_map = {}
        list_res = _call_db(transport, 'db/tasks', 'list_tasks', {'page': 1, 'page_size': 50, 'sort': 'updated_desc'})
        items = []
        if isinstance(list_res, dict):
            if isinstance(list_res.get('items'), list):
                items = list_res.get('items')
            elif isinstance(list_res.get('tasks'), list):
                items = list_res.get('tasks')
        elif isinstance(list_res, list):
            items = list_res
        for t in items:
            if not isinstance(t, dict):
                continue
            status_val = t.get('status')
            if isinstance(status_val, str) and status_val.lower() in ('done', 'cancelled'):
                continue
            projected = {'id': t.get('id'), 'title': t.get('title'), 'status': t.get('status'), 'priority': t.get('priority'), 'updated_at': t.get('updated_at')}
            task_queue.append(projected)
            if projected.get('id') is not None:
                task_map[projected.get('id')] = projected
            if len(task_queue) >= 50:
                break
        recent_24h_res = _call_db(transport, 'db/run_events', 'count_since', {'since_iso': since_24h_iso})
        recent_run_events_24h = _extract_count(recent_24h_res, 'count', 'recent_run_events_24h', 'total')
        if recent_run_events_24h is None:
            recent_run_events_24h = 0
        epoch_res = _call_db(transport, 'db/run_events', 'count_since', {'since_iso': epoch_iso})
        run_events_count = _extract_count(epoch_res, 'count', 'run_events', 'total', 'recent_run_events_24h')
        if run_events_count is None:
            if isinstance(metrics_counts, dict) and metrics_counts.get('run_events') is not None:
                run_events_count = _to_int(metrics_counts.get('run_events'), 0)
            else:
                run_events_count = 0
        recent_activity = []
        recent_res = _call_db(transport, 'db/run_events', 'list_recent', {'limit': 20})
        recent_items = []
        if isinstance(recent_res, dict):
            if isinstance(recent_res.get('items'), list):
                recent_items = recent_res.get('items')
            elif isinstance(recent_res.get('run_events'), list):
                recent_items = recent_res.get('run_events')
        elif isinstance(recent_res, list):
            recent_items = recent_res
        recent_items = recent_items[:20]
        title_cache = {}
        for it in recent_items:
            if not isinstance(it, dict):
                continue
            item = dict(it)
            if item.get('task_title') is None:
                task_id = item.get('task_id')
                title = None
                if task_id is not None and task_id in task_map:
                    title = task_map.get(task_id, {}).get('title')
                elif task_id is not None:
                    if task_id in title_cache:
                        title = title_cache.get(task_id)
                    else:
                        try:
                            gt = _call_db(transport, 'db/tasks', 'get_task', {'id': task_id})
                        except Exception:
                            gt = None
                        fetched_title = None
                        if isinstance(gt, dict):
                            task_obj = gt.get('task') if isinstance(gt.get('task'), dict) else gt
                            if isinstance(task_obj, dict):
                                fetched_title = task_obj.get('title')
                        title_cache[task_id] = fetched_title
                        title = fetched_title
                item['task_title'] = title
            recent_activity.append(item)
            if len(recent_activity) >= 20:
                break
        notes_res = _call_db(transport, 'db/notes', 'count_notes', {})
        notes_count = _extract_count(notes_res, 'count', 'total', 'notes')
        if notes_count is None:
            notes_count = 0
        artifacts_res = _call_db(transport, 'db/artifacts', 'count_artifacts', {})
        artifacts_count = _extract_count(artifacts_res, 'count', 'total', 'artifacts')
        if artifacts_count is None:
            artifacts_count = 0
        storage_res = _call_db(transport, 'db/artifacts', 'storage_bytes', {})
        storage_bytes = _extract_count(storage_res, 'storage_bytes', 'bytes', 'total_bytes', 'count', 'total')
        if storage_bytes is None:
            storage_bytes = 0
        return {'get_dashboard': {'metrics': {'open_tasks': _to_int(open_tasks, 0), 'in_progress': _to_int(in_progress, 0), 'blocked': _to_int(blocked, 0), 'completed_today': _to_int(completed_today, 0), 'recent_run_events_24h': _to_int(recent_run_events_24h, 0), 'storage_bytes': _to_int(storage_bytes, 0), 'counts': {'tasks': _to_int(tasks_count, 0), 'run_events': _to_int(run_events_count, 0), 'notes': _to_int(notes_count, 0), 'artifacts': _to_int(artifacts_count, 0)}}, 'recent_activity': recent_activity, 'task_queue': task_queue}}
    except Exception:
        return {'get_dashboard': {'metrics': {'open_tasks': 0, 'in_progress': 0, 'blocked': 0, 'completed_today': 0, 'recent_run_events_24h': 0, 'storage_bytes': 0, 'counts': {'tasks': 0, 'run_events': 0, 'notes': 0, 'artifacts': 0}}, 'task_queue': [], 'recent_activity': []}}
