import hashlib
import os
from datetime import datetime, timezone


def _resp(status, payload):
    out = dict(payload)
    out['status'] = status
    return out


def _err(status, msg):
    return {'error': msg, 'status': status}


def _err_list(status, msg):
    return {'items': [], 'status': status, 'error': msg}


def _err_create(status, msg):
    return {'id': None, 'name': None, 'created_at': None, 'status': status, 'error': msg}


def _err_member(status, msg, pid=None, uid=None):
    return {'project_id': pid, 'user_id': uid, 'status': status, 'error': msg}


def _call_db(transport, table, action, payload):
    bare = table[3:] if isinstance(table, str) and table.startswith('db/') else table
    fn = transport['call_db']
    last = None
    for t in (bare, 'db/' + bare):
        attempts = (
            lambda t=t: fn(t, action, payload),
            lambda t=t: fn(table=t, action=action, payload=payload),
            lambda t=t: fn(t, action, payload=payload),
            lambda t=t: fn({'table': t, 'action': action, 'payload': payload}),
        )
        for att in attempts:
            try:
                return att()
            except Exception as e:
                last = e
    raise last

def _get_nested(inputs, key):
    if not isinstance(inputs, dict):
        return None
    if key in inputs:
        return inputs.get(key)
    for sub_key in ('body', 'data', 'payload', 'params', 'query', 'path_params', 'path', 'headers'):
        sub = inputs.get(sub_key)
        if isinstance(sub, dict) and key in sub:
            return sub.get(key)
    return None


def _body(inputs):
    if isinstance(inputs, dict):
        for k in ('body', 'data', 'payload'):
            v = inputs.get(k)
            if isinstance(v, dict):
                return v
    return {}


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    def _ci_get(d, wanted):
        if not isinstance(d, dict):
            return None
        wl = wanted.lower()
        for k, v in d.items():
            if isinstance(k, str) and k.lower() == wl and v:
                return v
        return None
    def _clean(v):
        if isinstance(v, str) and v.strip():
            s = v.strip()
            if s.lower().startswith('bearer '):
                return s[7:].strip() or None
            return s
        return None
    # headers (case-insensitive) at top level
    headers = inputs.get('headers') if isinstance(inputs.get('headers'), dict) else {}
    for src in (headers, inputs):
        v = _ci_get(src, 'authorization')
        c = _clean(v)
        if c:
            return c
    # nested body/data/payload headers and direct fields
    for k in ('body', 'data', 'payload', 'params', 'query', 'request'):
        sub = inputs.get(k)
        if isinstance(sub, dict):
            if isinstance(sub.get('headers'), dict):
                c = _clean(_ci_get(sub['headers'], 'authorization'))
                if c:
                    return c
            c = _clean(_ci_get(sub, 'authorization'))
            if c:
                return c
            for tk in ('token', 'access_token'):
                c = _clean(sub.get(tk))
                if c:
                    return c
    # raw token/access_token top-level (case-insensitive keys)
    for tk in ('token', 'access_token', 'Authorization', 'authorization'):
        c = _clean(_ci_get(inputs, tk))
        if c:
            return c
    return None


def _parse_dt(val):
    if val is None:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    s = str(val).strip()
    if not s:
        return None
    try:
        if s.endswith('Z'):
            s2 = s[:-1] + '+00:00'
        else:
            s2 = s
        dt = datetime.fromisoformat(s2)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _is_expired(expires_at):
    if expires_at is None:
        return True
    exp = _parse_dt(expires_at)
    now = datetime.now(timezone.utc)
    if exp is not None:
        return not (exp > now)
    # fallback string comparison for ISO-like strings
    return not (str(expires_at) > now.isoformat())


def _unwrap(res, *keys):
    if isinstance(res, dict):
        for k in keys:
            if k in res and res.get(k) is not None:
                return res.get(k)
        return res
    return res


def _extract_session(res):
    if not isinstance(res, dict):
        return None
    for k in ('session', 'item', 'row', 'data'):
        v = res.get(k)
        if isinstance(v, dict):
            return v
    if 'user_id' in res or 'token_hash' in res or 'expires_at' in res:
        return res
    return None


def _extract_user(res):
    if not isinstance(res, dict):
        return None
    for k in ('user', 'item', 'row', 'data'):
        v = res.get(k)
        if isinstance(v, dict):
            return v
    if 'id' in res and ('email' in res or 'role' in res):
        return res
    return None


def _extract_project(res):
    if not isinstance(res, dict):
        return None
    for k in ('project', 'item', 'row', 'data'):
        v = res.get(k)
        if isinstance(v, dict):
            return v
    if 'id' in res and 'name' in res:
        return res
    return None


def _extract_list(res, *keys):
    if isinstance(res, list):
        return res
    if isinstance(res, dict):
        for k in keys:
            v = res.get(k)
            if isinstance(v, list):
                return v
        for k in ('items', 'rows', 'data', 'results'):
            v = res.get(k)
            if isinstance(v, list):
                return v
    return []


def _normalize_project(p):
    if not isinstance(p, dict):
        return None
    out = {}
    if 'id' in p:
        out['id'] = p.get('id')
    if 'name' in p:
        out['name'] = p.get('name')
    if 'created_at' in p:
        out['created_at'] = p.get('created_at')
    # include any of these if present, preserve order id,name,created_at
    return out


def _to_int(val):
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float) and val.is_integer():
        return int(val)
    if isinstance(val, str) and val.strip():
        try:
            return int(val.strip())
        except Exception:
            return None
    return None


def _project_id_from(inputs):
    if not isinstance(inputs, dict):
        return None
    def _pick(container, keys):
        if isinstance(container, dict):
            for k in keys:
                if container.get(k) is not None:
                    iv = _to_int(container.get(k))
                    if iv is not None:
                        return iv
        return None
    v = _pick(inputs, ('project_id', 'id'))
    if v is not None:
        return v
    v = _pick(inputs.get('params'), ('id', 'project_id'))
    if v is not None:
        return v
    for ck in ('body', 'data', 'payload', 'request', 'path_params', 'query'):
        v = _pick(inputs.get(ck), ('project_id', 'id'))
        if v is not None:
            return v
    return None


def _has_project_id_raw(inputs):
    if not isinstance(inputs, dict):
        return False
    containers = [inputs]
    for k in ('params', 'path_params', 'query', 'body', 'data', 'payload'):
        v = inputs.get(k)
        if isinstance(v, dict):
            containers.append(v)
    for c in containers:
        if c.get('project_id') is not None or c.get('id') is not None:
            return True
    return False


def _auth(inputs, transport):
    token = _extract_token(inputs)
    if not token:
        return None, _err(401, 'unauthorized')
    token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
    try:
        res = _call_db(transport, 'sessions', 'get_by_token_hash', {'token_hash': token_hash})
    except Exception as e:
        return None, _err(401, 'unauthorized')
    session = _extract_session(res)
    if not session:
        return None, _err(401, 'unauthorized')
    if _is_expired(session.get('expires_at')):
        return None, _err(401, 'unauthorized')
    user_id = session.get('user_id')
    if user_id is None:
        user_id = session.get('userId')
    uid = _to_int(user_id)
    if uid is None:
        return None, _err(401, 'unauthorized')
    try:
        ures = _call_db(transport, 'users', 'get_by_id', {'id': uid})
    except Exception:
        return None, _err(401, 'unauthorized')
    user = _extract_user(ures)
    if not user:
        return None, _err(401, 'unauthorized')
    return user, None


def _is_admin(user):
    return isinstance(user, dict) and user.get('role') == 'admin'


def _current_id(user):
    return _to_int(user.get('id')) if isinstance(user, dict) else None


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if not action:
        # infer from method/path if present
        method = str(inputs.get('method') or '').upper()
        path = str(inputs.get('path') or inputs.get('route') or '')
        if '/members' in path:
            action = 'projects_remove_member' if method == 'DELETE' else 'projects_add_member'
        elif method == 'POST':
            action = 'projects_create'
        else:
            action = 'projects_list'
    action = str(action).strip()
    # normalize alternative names
    aliases = {
        'list': 'projects_list', 'list_projects': 'projects_list',
        'create': 'projects_create', 'create_project': 'projects_create',
        'add_member': 'projects_add_member',
        'remove_member': 'projects_remove_member',
    }
    action = aliases.get(action, action)

    if action == 'projects_list':
        user, err = _auth(inputs, transport)
        if err:
            return _err_list(err.get('status', 401), err.get('error', 'unauthorized'))
        if _is_admin(user):
            res = _call_db(transport, 'projects', 'list_all', {})
            rows = _extract_list(res, 'projects', 'items', 'rows')
        else:
            uid = _current_id(user)
            res = _call_db(transport, 'memberships', 'list_project_ids_for_user', {'user_id': uid})
            ids_raw = _extract_list(res, 'project_ids', 'ids', 'items', 'rows')
            project_ids = []
            for x in ids_raw:
                if isinstance(x, dict):
                    v = x.get('project_id', x.get('id'))
                else:
                    v = x
                iv = _to_int(v)
                if iv is not None:
                    project_ids.append(iv)
            if not project_ids:
                rows = []
            else:
                res2 = _call_db(transport, 'projects', 'get_many_by_ids', {'ids': project_ids})
                rows = _extract_list(res2, 'projects', 'items', 'rows')
        items = []
        for r in rows:
            n = _normalize_project(r)
            if n is not None:
                items.append(n)
        return {'items': items, 'status': 200}

    if action == 'projects_create':
        user, err = _auth(inputs, transport)
        if err:
            return _err_create(err.get('status', 401), err.get('error', 'unauthorized'))
        if not _is_admin(user):
            return _err_create(403, 'forbidden')
        body = _body(inputs)
        name_raw = body.get('name') if 'name' in body else inputs.get('name')
        if not isinstance(name_raw, str) or not name_raw.strip():
            return _err_create(400, 'name is required')
        name = name_raw.strip()
        res = _call_db(transport, 'projects', 'create_project', {'name': name})
        project = _extract_project(res)
        new_id = None
        if project:
            new_id = _to_int(project.get('id'))
        if new_id is None and isinstance(res, dict):
            new_id = _to_int(res.get('id'))
        if new_id is None:
            return _err_create(500, 'failed to create project')
        uid = _current_id(user)
        try:
            _call_db(transport, 'memberships', 'add_membership', {'user_id': uid, 'project_id': new_id})
        except Exception:
            pass
        proj_out = _normalize_project(project) if project else {'id': new_id, 'name': name}
        if 'id' not in proj_out:
            proj_out['id'] = new_id
        if 'name' not in proj_out:
            proj_out['name'] = name
        return {'id': proj_out.get('id'), 'name': proj_out.get('name'), 'created_at': proj_out.get('created_at'), 'status': 201}

    if action == 'projects_add_member':
        effective_project_id = _project_id_from(inputs)
        pid = effective_project_id
        user, err = _auth(inputs, transport)
        if err:
            return _err_member(err.get('status', 401), err.get('error', 'unauthorized'), pid, None)
        if not _is_admin(user):
            return _err_member(403, 'forbidden', pid, None)
        if pid is None or pid <= 0:
            return _err_member(400, 'invalid project id', pid, None)
        res = _call_db(transport, 'projects', 'get_by_id', {'id': pid})
        project = _extract_project(res)
        if not project:
            return _err_member(404, 'project not found', pid, None)
        body = _body(inputs)
        target_id = None
        if 'user_id' in body and body.get('user_id') is not None:
            target_id = _to_int(body.get('user_id'))
            if target_id is None or target_id <= 0:
                return _err_member(400, 'invalid user_id', pid, None)
            ures = _call_db(transport, 'users', 'get_by_id', {'id': target_id})
            tuser = _extract_user(ures)
            if not tuser:
                return _err_member(404, 'user not found', pid, target_id)
            target_id = _to_int(tuser.get('id')) or target_id
        elif 'user_id' in inputs and inputs.get('user_id') is not None:
            target_id = _to_int(inputs.get('user_id'))
            if target_id is None or target_id <= 0:
                return _err_member(400, 'invalid user_id', pid, None)
            ures = _call_db(transport, 'users', 'get_by_id', {'id': target_id})
            tuser = _extract_user(ures)
            if not tuser:
                return _err_member(404, 'user not found', pid, target_id)
            target_id = _to_int(tuser.get('id')) or target_id
        elif body.get('email') or inputs.get('email'):
            email = body.get('email') or inputs.get('email')
            if not isinstance(email, str) or not email.strip():
                return _err_member(400, 'invalid email', pid, None)
            ures = _call_db(transport, 'users', 'get_by_email', {'email': email.strip()})
            tuser = _extract_user(ures)
            if not tuser:
                return _err_member(404, 'user not found', pid, None)
            target_id = _to_int(tuser.get('id'))
            if target_id is None:
                return _err_member(404, 'user not found', pid, None)
        else:
            return _err_member(400, 'user_id or email is required', pid, None)
        _call_db(transport, 'memberships', 'add_membership', {'project_id': pid, 'user_id': target_id})
        return {'project_id': pid, 'user_id': target_id, 'status': 200}

    if action == 'projects_remove_member':
        effective_project_id = _project_id_from(inputs)
        pid = effective_project_id
        user, err = _auth(inputs, transport)
        if err:
            return _err_member(err.get('status', 401), err.get('error', 'unauthorized'), pid, None)
        if not _is_admin(user):
            return _err_member(403, 'forbidden', pid, None)
        if pid is None or pid <= 0:
            return _err_member(400, 'invalid project id', pid, None)
        res = _call_db(transport, 'projects', 'get_by_id', {'id': pid})
        project = _extract_project(res)
        if not project:
            return _err_member(404, 'project not found', pid, None)
        body = _body(inputs)
        raw_uid = None
        if isinstance(body, dict) and body.get('user_id') is not None:
            raw_uid = body.get('user_id')
        elif isinstance(inputs.get('query'), dict) and inputs['query'].get('user_id') is not None:
            raw_uid = inputs['query'].get('user_id')
        elif inputs.get('user_id') is not None:
            raw_uid = inputs.get('user_id')
        else:
            for k in ('params', 'path_params'):
                v = inputs.get(k)
                if isinstance(v, dict) and v.get('user_id') is not None:
                    raw_uid = v.get('user_id')
                    break
        target_id = _to_int(raw_uid) if raw_uid is not None else None
        if target_id is None or target_id <= 0:
            return _err_member(400, 'invalid user_id', pid, None)
        ures = _call_db(transport, 'users', 'get_by_id', {'id': target_id})
        tuser = _extract_user(ures)
        if not tuser:
            return _err_member(404, 'user not found', pid, target_id)
        _call_db(transport, 'memberships', 'remove_membership', {'project_id': pid, 'user_id': target_id})
        try:
            _call_db(transport, 'tasks', 'unassign_by_user_in_project', {'project_id': pid, 'user_id': target_id})
        except Exception:
            pass
        return {'project_id': pid, 'user_id': target_id, 'status': 200}

    return {'items': [], 'status': 404, 'error': 'unknown action'}
