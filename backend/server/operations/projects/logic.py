import os
import json
import hmac
import hashlib
import base64
import time


def _secret():
    return os.environ.get('TOKEN_SECRET') or os.environ.get('JWT_SECRET') or 'dev-secret-change-me'


def _cors_origin():
    origin = os.environ.get('FRONTEND_ORIGIN') or os.environ.get('CORS_ORIGIN') or ''
    if origin == '*':
        return ''
    return origin


def _headers():
    h = {}
    origin = _cors_origin()
    if origin:
        h['Access-Control-Allow-Origin'] = origin
        h['Access-Control-Allow-Credentials'] = 'true'
    h['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    h['Access-Control-Allow-Methods'] = 'GET, POST, DELETE, OPTIONS'
    return h


def _resp(status, payload):
    out = dict(payload)
    out['_response'] = {'status': status, 'headers': _headers(), 'body': dict(payload)}
    return out


def _err(status, msg):
    return _resp(status, {'error': str(msg)})


def _b64decode(s):
    if isinstance(s, bytes):
        s = s.decode('utf-8', 'ignore')
    s = str(s).strip()
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def _get_header(inputs, name):
    if not isinstance(inputs, dict):
        return None
    # direct keys
    for k in ('authorization', 'Authorization', 'token', 'access_token'):
        if k in inputs and inputs.get(k):
            v = str(inputs.get(k))
            if k.lower() == 'authorization':
                return v
            return v
    for hk in ('headers', '_headers', 'request_headers'):
        hdrs = inputs.get(hk)
        if isinstance(hdrs, dict):
            for k, v in hdrs.items():
                if str(k).lower() == name.lower() and v:
                    return str(v)
    # nested request
    req = inputs.get('_request') or inputs.get('request')
    if isinstance(req, dict):
        return _get_header(req, name)
    return None


def _verify_token(inputs):
    auth = _get_header(inputs, 'authorization')
    if not auth:
        return None, 'Missing or invalid authorization token'
    token = auth.strip()
    if token.lower().startswith('bearer '):
        token = token[7:].strip()
    if not token:
        return None, 'Missing or invalid authorization token'
    secret = _secret()
    parts = token.split('.')
    payload = None
    verified = False
    try:
        if len(parts) == 3:
            signing_input = (parts[0] + '.' + parts[1]).encode('utf-8')
            expected = base64.urlsafe_b64encode(hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()).decode('utf-8').rstrip('=')
            provided = parts[2].strip().rstrip('=')
            # also try raw digest comparison via decode
            if hmac.compare_digest(expected, provided):
                verified = True
            else:
                try:
                    exp_raw = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
                    prov_raw = _b64decode(parts[2])
                    if hmac.compare_digest(exp_raw, prov_raw):
                        verified = True
                except Exception:
                    pass
            if not verified:
                return None, 'Missing or invalid authorization token'
            payload = json.loads(_b64decode(parts[1]).decode('utf-8'))
        elif len(parts) == 2:
            signing_input = parts[0].encode('utf-8')
            expected = base64.urlsafe_b64encode(hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()).decode('utf-8').rstrip('=')
            provided = parts[1].strip().rstrip('=')
            if hmac.compare_digest(expected, provided):
                verified = True
            else:
                try:
                    exp_raw = hmac.new(secret.encode('utf-8'), signing_input, hashlib.sha256).digest()
                    prov_raw = _b64decode(parts[1])
                    if hmac.compare_digest(exp_raw, prov_raw):
                        verified = True
                except Exception:
                    pass
            if not verified:
                return None, 'Missing or invalid authorization token'
            payload = json.loads(_b64decode(parts[0]).decode('utf-8'))
        elif len(parts) == 1:
            # plain signed payload fallback: try decode json and verify signature in separate field not possible -> reject
            return None, 'Missing or invalid authorization token'
        else:
            return None, 'Missing or invalid authorization token'
    except Exception:
        return None, 'Missing or invalid authorization token'
    if not isinstance(payload, dict):
        return None, 'Missing or invalid authorization token'
    exp = payload.get('exp')
    if exp is not None:
        try:
            if int(exp) < int(time.time()):
                return None, 'Token expired'
        except Exception:
            return None, 'Missing or invalid authorization token'
    return payload, None


def _user_id_from_token(payload):
    for k in ('user_id', 'id', 'sub', 'userId'):
        v = payload.get(k)
        if v is not None:
            try:
                iv = int(v)
                if iv > 0:
                    return iv
            except Exception:
                pass
    return None


def _body(inputs):
    if isinstance(inputs, dict):
        b = inputs.get('body')
        if isinstance(b, dict):
            return b
        if isinstance(b, str) and b.strip():
            try:
                parsed = json.loads(b)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
    return {}


def _get_field(inputs, *names):
    body = _body(inputs)
    for n in names:
        if n in body and body.get(n) is not None:
            return body.get(n)
    for n in names:
        if isinstance(inputs, dict) and n in inputs and inputs.get(n) is not None:
            return inputs.get(n)
    return None


def _path_id(inputs):
    # :id declared string, coerce int>0 else None
    candidates = []
    if isinstance(inputs, dict):
        for container_key in ('path_params', 'params', '_path_params', 'pathParams'):
            c = inputs.get(container_key)
            if isinstance(c, dict) and 'id' in c:
                candidates.append(c.get('id'))
        if 'id' in inputs:
            candidates.append(inputs.get('id'))
        # also project_id as fallback only if id absent
        if not candidates and 'project_id' in inputs:
            candidates.append(inputs.get('project_id'))
    for cand in candidates:
        try:
            if isinstance(cand, bool):
                return None
            iv = int(str(cand).strip()) if isinstance(cand, str) else int(cand)
            if iv > 0:
                return iv
            return None
        except Exception:
            return None
    return None


def _positive_int(v):
    try:
        if isinstance(v, bool):
            return None
        if isinstance(v, float) and not v.is_integer():
            return None
        iv = int(str(v).strip()) if isinstance(v, str) else int(v)
        if iv > 0:
            return iv
    except Exception:
        return None
    return None


def _normalize_project(p):
    if not isinstance(p, dict):
        return None
    try:
        pid = int(p.get('id'))
    except Exception:
        return None
    return {'id': pid, 'name': p.get('name', ''), 'created_at': p.get('created_at', '')}


def _call(transport, table, action, payload):
    return transport['call_db'](table, action, payload)


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = transport.get('action') if isinstance(transport, dict) else None
    if not action:
        action = inputs.get('action')
    if not action:
        # infer from method/path if present
        method = str(inputs.get('method') or inputs.get('_method') or '').upper()
        path = str(inputs.get('path') or inputs.get('_path') or inputs.get('route') or '')
        if '/members' in path and method == 'DELETE':
            action = 'remove_member'
        elif '/members' in path and method == 'POST':
            action = 'add_member'
        elif method == 'POST':
            action = 'create_project'
        elif method == 'GET':
            action = 'list_projects'
    action = str(action or '').strip()
    # Auth on ALL routes
    payload, auth_err = _verify_token(inputs)
    if auth_err or payload is None:
        return _err(401, auth_err or 'Unauthorized')
    role = str(payload.get('role') or '').strip().lower()
    token_user_id = _user_id_from_token(payload)
    is_admin = (role == 'admin')
    try:
        if action == 'list_projects':
            if is_admin:
                result = _call(transport, 'projects', 'list_projects', {}) or {}
                raw = result.get('projects') if isinstance(result, dict) else result
                projects = []
                if isinstance(raw, list):
                    for p in raw:
                        np = _normalize_project(p)
                        if np:
                            projects.append(np)
                return _resp(200, {'projects': projects})
            else:
                if token_user_id is None:
                    return _err(401, 'Missing or invalid authorization token')
                result = _call(transport, 'memberships', 'list_project_ids_for_user', {'user_id': token_user_id}) or {}
                ids = []
                if isinstance(result, dict):
                    if isinstance(result.get('project_ids'), list):
                        ids = result.get('project_ids')
                    elif isinstance(result.get('memberships'), list):
                        for m in result.get('memberships'):
                            if isinstance(m, dict) and m.get('project_id') is not None:
                                ids.append(m.get('project_id'))
                            elif isinstance(m, (int, str)):
                                ids.append(m)
                projects = []
                for pid_raw in ids:
                    pid = _positive_int(pid_raw)
                    if pid is None:
                        continue
                    try:
                        res = _call(transport, 'projects', 'get_project_by_id', {'id': pid}) or {}
                    except Exception:
                        continue
                    if not isinstance(res, dict):
                        continue
                    if res.get('found') is False:
                        continue
                    proj = res.get('project') if isinstance(res.get('project'), dict) else res
                    # if res is wrapper without project and without id, skip
                    if not isinstance(proj, dict) or proj.get('id') is None:
                        continue
                    np = _normalize_project(proj)
                    if np:
                        projects.append(np)
                return _resp(200, {'projects': projects})
        elif action == 'create_project':
            if not is_admin:
                return _err(403, 'Forbidden: admin role required')
            name_raw = _get_field(inputs, 'name')
            if not isinstance(name_raw, str) or not name_raw.strip():
                return _err(400, 'name is required and must be a non-empty string')
            name = name_raw.strip()
            result = _call(transport, 'projects', 'create_project', {'name': name}) or {}
            if isinstance(result, dict) and result.get('error'):
                return _err(400, str(result.get('error')))
            new_id = None
            created_at = ''
            proj_name = name
            if isinstance(result, dict):
                if result.get('id') is not None:
                    new_id = _positive_int(result.get('id'))
                proj = result.get('project')
                if isinstance(proj, dict):
                    if proj.get('id') is not None:
                        new_id = _positive_int(proj.get('id')) or new_id
                    if proj.get('name'):
                        proj_name = proj.get('name')
                    if proj.get('created_at'):
                        created_at = proj.get('created_at')
                if result.get('created_at'):
                    created_at = result.get('created_at')
                if result.get('name'):
                    proj_name = result.get('name')
            if new_id is None:
                return _err(400, 'Failed to create project')
            creator_id = token_user_id
            if creator_id is not None:
                try:
                    _call(transport, 'memberships', 'add_membership', {'project_id': new_id, 'user_id': creator_id})
                except Exception:
                    pass
            return _resp(201, {'id': new_id, 'name': proj_name, 'created_at': created_at})
        elif action == 'add_member':
            if not is_admin:
                return _err(403, 'Forbidden: admin role required')
            project_id = _path_id(inputs)
            if project_id is None:
                return _err(404, 'Project not found')
            user_raw = _get_field(inputs, 'user_id', 'member_id')
            user_id = _positive_int(user_raw)
            if user_id is None:
                return _err(400, 'user_id is required and must be a positive integer')
            proj_res = _call(transport, 'projects', 'get_project_by_id', {'id': project_id}) or {}
            if not isinstance(proj_res, dict) or proj_res.get('found') is False or not isinstance(proj_res.get('project'), dict):
                # some db impls return project directly without found flag
                if isinstance(proj_res, dict) and isinstance(proj_res.get('project'), dict):
                    pass
                elif isinstance(proj_res, dict) and proj_res.get('id') is not None and proj_res.get('found') is not False:
                    pass
                else:
                    return _err(404, 'Project not found')
            user_res = _call(transport, 'users', 'get_user_by_id', {'id': user_id}) or {}
            if not isinstance(user_res, dict) or user_res.get('found') is False or not isinstance(user_res.get('user'), dict):
                if isinstance(user_res, dict) and isinstance(user_res.get('user'), dict):
                    pass
                elif isinstance(user_res, dict) and user_res.get('id') is not None and user_res.get('found') is not False:
                    pass
                else:
                    return _err(400, 'User not found')
            add_res = _call(transport, 'memberships', 'add_membership', {'project_id': project_id, 'user_id': user_id}) or {}
            added = True
            if isinstance(add_res, dict) and 'added' in add_res:
                added = bool(add_res.get('added'))
                # idempotent: if already member, treat as added True for consistency if found
                if not added and add_res.get('found'):
                    added = True
            return _resp(200, {'project_id': project_id, 'user_id': user_id, 'added': bool(added)})
        elif action == 'remove_member':
            if not is_admin:
                return _err(403, 'Forbidden: admin role required')
            project_id = _path_id(inputs)
            if project_id is None:
                return _err(404, 'Project not found')
            user_raw = _get_field(inputs, 'user_id', 'member_id')
            user_id = _positive_int(user_raw)
            if user_id is None:
                return _err(400, 'user_id is required and must be a positive integer')
            proj_res = _call(transport, 'projects', 'get_project_by_id', {'id': project_id}) or {}
            if not isinstance(proj_res, dict) or proj_res.get('found') is False or not isinstance(proj_res.get('project'), dict):
                if isinstance(proj_res, dict) and isinstance(proj_res.get('project'), dict):
                    pass
                elif isinstance(proj_res, dict) and proj_res.get('id') is not None and proj_res.get('found') is not False:
                    pass
                else:
                    return _err(404, 'Project not found')
            rem_res = _call(transport, 'memberships', 'remove_membership', {'project_id': project_id, 'user_id': user_id}) or {}
            deleted = False
            if isinstance(rem_res, dict) and 'deleted' in rem_res:
                deleted = bool(rem_res.get('deleted'))
            unassigned = 0
            try:
                un_res = _call(transport, 'tasks', 'unassign_tasks_for_user', {'project_id': project_id, 'assignee_id': user_id}) or {}
                if isinstance(un_res, dict):
                    if isinstance(un_res.get('updated'), (int, float)):
                        unassigned = int(un_res.get('updated'))
                    elif isinstance(un_res.get('unassigned'), (int, float)):
                        unassigned = int(un_res.get('unassigned'))
                    elif isinstance(un_res.get('count'), (int, float)):
                        unassigned = int(un_res.get('count'))
            except Exception:
                unassigned = 0
            return _resp(200, {'project_id': project_id, 'user_id': user_id, 'deleted': bool(deleted), 'unassigned': int(unassigned)})
        else:
            return _err(404, 'Unknown action')
    except Exception as e:
        return _err(500, str(e) or 'Internal server error')

# CONFIRM: canonical projects operations preserved unchanged (list_projects, create_project, add_member, remove_member).
