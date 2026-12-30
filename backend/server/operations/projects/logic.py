def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _auth(transport):
    for src in (transport.get('user'), transport.get('actor')):
        if isinstance(src, dict) and (src.get('id') or src.get('email')):
            return {"id": src.get('id') or src.get('user_id'), "email": src.get('email') or ""}
    try:
        res = transport['call_service']('operations/auth', 'verify_session', {"headers": transport.get('headers', {}), "cookies": transport.get('cookies', {})})
    except Exception:
        return None
    if not isinstance(res, dict):
        return None
    if res.get('valid') is False or res.get('authenticated') is False or res.get('ok') is False:
        return None
    user = res.get('user') or res.get('actor') or res.get('session') or res
    if isinstance(user, dict) and isinstance(user.get('user'), dict):
        user = user['user']
    if not isinstance(user, dict):
        user = res
    actor_id = user.get('id') or user.get('user_id') or res.get('user_id') or res.get('actor_id')
    actor_email = user.get('email') or res.get('email') or res.get('actor_email') or ""
    if actor_id is None and not actor_email and not res.get('valid') and not res.get('authenticated'):
        return None
    return {"id": actor_id, "email": actor_email or ""}

def _log(transport, actor, action, entity_id, summary, old=None, new=None):
    try:
        transport['call_db']('activity_log', 'log_activity', {
            "action": action, "entity_type": "project", "entity_id": entity_id,
            "project_id": entity_id, "actor_id": actor.get('id') if actor else None,
            "actor_email": actor.get('email') if actor else "",
            "summary": summary, "old_values": old, "new_values": new,
        })
    except Exception:
        pass

def _flat(row):
    row = row or {}
    if isinstance(row.get('project'), dict):
        row = row['project']
    return {
        "id": row.get('id'), "key": row.get('key') or "", "name": row.get('name') or "",
        "description": row.get('description') or "", "archived": bool(row.get('archived')),
        "created_by": row.get('created_by'), "created_at": str(row.get('created_at') or ""),
        "project": row,
    }

def _truthy(v):
    return v is True or (isinstance(v, str) and v.lower() in ('true', '1', 'yes'))

def _get_old(transport, pid):
    try:
        r = transport['call_db']('projects', 'get_project', {"id": pid})
        return r.get('project', r) if isinstance(r, dict) else r
    except Exception:
        return None

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get('action')
    actor = _auth(transport)
    if actor is None:
        return _err(401, "Unauthorized")
    try:
        if action == 'projects_list':
            if inputs.get('archived') is not None:
                archived = _truthy(inputs['archived']) if isinstance(inputs['archived'], str) else inputs['archived']
            elif _truthy(inputs.get('include_archived')):
                archived = None
            else:
                archived = False
            payload = {"archived": archived}
            if inputs.get('search') is not None:
                payload['search'] = inputs['search']
            res = transport['call_db']('projects', 'list_projects', payload)
            projects = res.get('projects', []) if isinstance(res, dict) else (res or [])
            return {"count": len(projects), "projects": projects}
        if action == 'projects_create':
            name = inputs.get('name').strip() if isinstance(inputs.get('name'), str) else inputs.get('name')
            key = inputs.get('key').strip().upper() if isinstance(inputs.get('key'), str) else inputs.get('key')
            if not name or not key:
                return _err(400, "name and key are required")
            res = transport['call_db']('projects', 'create_project', {
                "name": name, "key": key, "description": inputs.get('description') or "",
                "created_by": actor.get('id'),
            })
            out = _flat(res)
            _log(transport, actor, 'project_created', out['id'], f"Project {key} created", new=out['project'])
            return out
        if action == 'projects_update':
            pid = inputs.get('id')
            if pid is None:
                return _err(400, "id is required")
            old = _get_old(transport, pid)
            payload = {"id": pid}
            if inputs.get('name') is not None:
                payload['name'] = inputs['name'].strip() if isinstance(inputs['name'], str) else inputs['name']
                if not payload['name']:
                    return _err(400, "name must not be empty")
            if inputs.get('key') is not None:
                payload['key'] = inputs['key'].strip().upper() if isinstance(inputs['key'], str) else inputs['key']
                if not payload['key']:
                    return _err(400, "key must not be empty")
            if inputs.get('description') is not None:
                payload['description'] = inputs['description']
            if inputs.get('archived') is not None:
                payload['archived'] = inputs['archived']
            res = transport['call_db']('projects', 'update_project', payload)
            out = _flat(res)
            _log(transport, actor, 'project_updated', pid, f"Project {out.get('key') or pid} updated", old=old, new=out['project'])
            return out
        if action == 'projects_delete':
            pid = inputs.get('id')
            if pid is None:
                return _err(400, "id is required")
            mode = inputs.get('mode').lower() if isinstance(inputs.get('mode'), str) else inputs.get('mode')
            old = _get_old(transport, pid)
            if mode == 'archive':
                res = transport['call_db']('projects', 'archive_project', {"id": pid, "archived": True})
                row = res.get('project', res) if isinstance(res, dict) else res
                _log(transport, actor, 'project_archived', pid, f"Project {pid} archived", old=old, new=row)
                return {"id": pid, "archived": True, "deleted": False, "project": row}
            res = transport['call_db']('projects', 'delete_project', {"id": pid})
            _log(transport, actor, 'project_deleted', pid, f"Project {pid} deleted", old=old)
            return {"id": pid, "archived": False, "deleted": True, "project": None}
        return _err(400, f"Unknown action: {action}")
    except Exception as e:
        msg = str(e)
        low = msg.lower()
        if 'not found' in low or 'does not exist' in low or 'no rows' in low:
            return _err(404, msg)
        if 'duplicate' in low or 'unique' in low or 'already exists' in low:
            return _err(409, msg)
        return _err(400, msg)
