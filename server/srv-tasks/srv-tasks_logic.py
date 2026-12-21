import json

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'actor_role': 'string?', 'task_id': 'string?', 'title': 'string?', 'description': 'string?', 'assignee': 'string?', 'status': 'string?', 'due_date': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'task': 'dict?', 'tasks': 'list?'})
    ctx.uses('json')
    ctx.data('tasks-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs):
    # Assumption: missing/unknown actor_role treated as Regular; Regular restricted conservatively (no identifiable own tasks).
    try:
        def _err(s, m):
            return {'ok': False, 'status': s, 'error': m}
        if not isinstance(inputs, dict):
            return _err(400, 'invalid inputs')
        vals = {}
        for f in ['actor_role','task_id','title','description','assignee','status','due_date']:
            v = inputs.get(f)
            if v is None:
                vals[f] = ''
            elif not isinstance(v, str):
                return _err(400, 'invalid field type: ' + f)
            else:
                vals[f] = v.strip()
        asset = None
        try:
            a = inputs.get('_assets') or {}
            if isinstance(a, dict):
                asset = a.get('tasks-store.json')
        except Exception:
            asset = None
        store = {'tasks': {}}
        parsed = None
        if isinstance(asset, dict):
            parsed = asset
        elif isinstance(asset, str) and asset.strip():
            try:
                parsed = json.loads(asset)
            except Exception:
                parsed = None
        if isinstance(parsed, dict) and isinstance(parsed.get('tasks'), dict):
            try:
                store = json.loads(json.dumps({'tasks': parsed.get('tasks')}))
            except Exception:
                store = {'tasks': {}}
        norm = {}
        for k, v in store.get('tasks', {}).items():
            if not isinstance(k, str) or not k.strip() or not isinstance(v, dict):
                continue
            t = {}
            for tf in ['task_id','title','description','assignee','status','due_date']:
                tv = v.get(tf, '')
                t[tf] = tv.strip() if isinstance(tv, str) else ('' if tv is None else str(tv))
            if not t['task_id']:
                t['task_id'] = k
            if t['status'] not in ('open','in_progress','done'):
                t['status'] = 'open' if not t['status'] else t['status']
            norm[k] = t
        store = {'tasks': norm}
        def _persist():
            try:
                if isinstance(asset, dict):
                    nd = json.loads(json.dumps(store))
                    asset.clear()
                    asset.update(nd)
            except Exception:
                pass
        role = vals.get('actor_role','').lower()
        kind = 'privileged' if role in ('administrator','manager') else ('staff' if role == 'staff' else 'regular')
        if vals.get('status') and vals['status'] not in ('open','in_progress','done'):
            return _err(400, 'invalid status')
        op = 'update' if vals.get('task_id') else ('create' if vals.get('title') else 'list')
        if op == 'list':
            if kind == 'regular':
                return {'ok': True, 'status': 200, 'tasks': []}
            return {'ok': True, 'status': 200, 'tasks': [dict(store['tasks'][k]) for k in sorted(store['tasks'])]}
        if op == 'create':
            if kind == 'regular':
                return _err(403, 'forbidden')
            n = 1
            while ('task-' + str(n)) in store['tasks']:
                n += 1
            nid = 'task-' + str(n)
            task = {'task_id': nid, 'title': vals['title'], 'description': vals.get('description',''), 'assignee': vals.get('assignee',''), 'status': vals.get('status') or 'open', 'due_date': vals.get('due_date','')}
            store['tasks'][nid] = task
            _persist()
            return {'ok': True, 'status': 201, 'task': dict(task)}
        if kind == 'regular':
            return _err(403, 'forbidden')
        tid = vals['task_id']
        existing = store['tasks'].get(tid)
        if existing is None:
            return _err(404, 'task not found')
        if kind == 'staff' and vals.get('assignee') and existing.get('assignee') and vals['assignee'] != existing.get('assignee'):
            return _err(403, 'forbidden')
        updated = dict(existing)
        for tf in ['title','description','assignee','status','due_date']:
            if vals.get(tf):
                updated[tf] = vals[tf]
        updated['task_id'] = tid
        store['tasks'][tid] = updated
        _persist()
        return {'ok': True, 'status': 200, 'task': dict(updated)}
    except Exception:
        return {'ok': False, 'status': 500, 'error': 'internal error'}
# <<< handle
