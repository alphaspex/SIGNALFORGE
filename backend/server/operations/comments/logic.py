import os
import secrets
import hmac
import hashlib
import base64
import json
import time


def _b64url_decode(s):
    if isinstance(s, str):
        s = s.encode()
    s = s.strip()
    pad = b'=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def _secret():
    v = os.environ.get('TOKEN_SECRET')
    if isinstance(v, str) and v.strip():
        return v.strip()
    generated = secrets.token_hex(32)
    os.environ['TOKEN_SECRET'] = generated
    return generated


def _extract_token(inputs, transport):
    candidates = []
    if isinstance(inputs, dict):
        candidates.append(inputs.get('authorization'))
        candidates.append(inputs.get('Authorization'))
        candidates.append(inputs.get('token'))
        candidates.append(inputs.get('access_token'))
        headers = inputs.get('headers')
        if isinstance(headers, dict):
            for k, v in headers.items():
                if isinstance(k, str) and k.lower() == 'authorization':
                    candidates.append(v)
        for container_key in ('_headers', 'request', 'meta'):
            c = inputs.get(container_key)
            if isinstance(c, dict):
                h = c.get('headers')
                if isinstance(h, dict):
                    for k, v in h.items():
                        if isinstance(k, str) and k.lower() == 'authorization':
                            candidates.append(v)
                candidates.append(c.get('authorization'))
    if isinstance(transport, dict):
        candidates.append(transport.get('authorization'))
        headers = transport.get('headers')
        if isinstance(headers, dict):
            for k, v in headers.items():
                if isinstance(k, str) and k.lower() == 'authorization':
                    candidates.append(v)
    for cand in candidates:
        if cand and isinstance(cand, str) and cand.strip():
            tok = cand.strip()
            if tok.lower().startswith('bearer '):
                tok = tok[7:].strip()
            if tok:
                return tok
    return None


def _verify_token(inputs, transport):
    token = _extract_token(inputs, transport)
    if not token:
        return None, 'missing token'
    parts = token.split('.')
    if len(parts) != 2:
        return None, 'invalid token'
    payload_b64, sig_b64 = parts
    if not payload_b64 or not sig_b64:
        return None, 'invalid token'
    try:
        expected_sig_b64 = base64.urlsafe_b64encode(hmac.new(str(_secret()).encode(), payload_b64.encode(), hashlib.sha256).digest()).decode().rstrip('=')
    except Exception:
        return None, 'invalid token'
    try:
        sig_ok = hmac.compare_digest(expected_sig_b64, sig_b64)
        if not sig_ok:
            sig_ok = hmac.compare_digest(_b64url_decode(expected_sig_b64), _b64url_decode(sig_b64))
    except Exception:
        return None, 'invalid token'
    if not sig_ok:
        return None, 'invalid token'
    try:
        payload = json.loads(_b64url_decode(payload_b64))
    except Exception:
        return None, 'invalid token'
    if not isinstance(payload, dict):
        return None, 'invalid token'
    if 'exp' not in payload or payload.get('exp') is None:
        return None, 'invalid token'
    try:
        if isinstance(payload.get('exp'), bool) or int(payload.get('exp')) <= int(time.time()):
            return None, 'token expired'
    except Exception:
        return None, 'invalid token'
    sub = payload.get('sub')
    if sub is None:
        sub = payload.get('user_id')
    if sub is None:
        sub = payload.get('id')
    if isinstance(sub, bool):
        return None, 'invalid token'
    try:
        user_id = int(sub)
    except Exception:
        return None, 'invalid token'
    email = payload.get('email')
    if not isinstance(email, str) or not email.strip():
        return None, 'invalid token'
    role = payload.get('role')
    if not isinstance(role, str) or not role.strip():
        return None, 'invalid token'
    return {'user_id': user_id, 'email': email, 'role': role, 'payload': payload}, None


def _err(status, message):
    return {'error': message, '_response': {'status': status, 'body': {'error': message}}}


def _parse_task_id(inputs):
    raw = None
    if isinstance(inputs, dict):
        raw = inputs.get('id')
        if raw is None:
            raw = inputs.get('task_id')
        if raw is None and isinstance(inputs.get('params'), dict):
            raw = inputs['params'].get('id') or inputs['params'].get('task_id')
        if raw is None and isinstance(inputs.get('path_params'), dict):
            raw = inputs['path_params'].get('id') or inputs['path_params'].get('task_id')
    try:
        if isinstance(raw, bool):
            return None
        if isinstance(raw, float) and not raw.is_integer():
            return None
        val = int(str(raw).strip()) if isinstance(raw, str) else int(raw)
    except Exception:
        return None
    if val <= 0:
        return None
    return val


def _check_membership(transport, task_id, auth):
    try:
        res = transport['call_db']('db/tasks', 'get_task_by_id', {'id': task_id})
    except Exception:
        return None, _err(404, 'task not found')
    if not isinstance(res, dict) or not res.get('found') or not isinstance(res.get('task'), dict):
        return None, _err(404, 'task not found')
    task = res['task']
    if auth.get('role') == 'admin':
        return task, None
    project_id = task.get('project_id')
    try:
        project_id = int(project_id)
    except Exception:
        return None, _err(403, 'forbidden')
    try:
        mres = transport['call_db']('db/memberships', 'get_membership', {'project_id': project_id, 'user_id': auth['user_id']})
    except Exception:
        return None, _err(403, 'forbidden')
    if not isinstance(mres, dict) or not mres.get('found'):
        return None, _err(403, 'forbidden')
    return task, None


def _shape_comment(c, fallback=None):
    fallback = fallback or {}
    if not isinstance(c, dict):
        c = {}
    return {'id': c.get('id', fallback.get('id')), 'task_id': c.get('task_id', fallback.get('task_id')), 'user_id': c.get('user_id', fallback.get('user_id')), 'body': c.get('body', fallback.get('body')), 'created_at': c.get('created_at', fallback.get('created_at'))}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    if not action:
        method = str(inputs.get('method') or '').upper()
        path = str(inputs.get('path') or inputs.get('route') or '')
        if '/comments' in path:
            action = 'create_comment' if method == 'POST' else 'list_comments'
    if action == 'health':
        return {'status': 'ok'}
    if action == 'list_comments':
        auth, auth_err = _verify_token(inputs, transport)
        if auth_err:
            return _err(401, 'unauthorized')
        task_id = _parse_task_id(inputs)
        if task_id is None:
            return _err(404, 'task not found')
        task, err = _check_membership(transport, task_id, auth)
        if err:
            return err
        try:
            res = transport['call_db']('db/comments', 'list_comments_by_task', {'task_id': task_id})
        except Exception:
            return _err(500, 'internal error')
        comments = []
        if isinstance(res, dict) and isinstance(res.get('comments'), list):
            comments = res['comments']
        shaped = [_shape_comment(c) for c in comments if isinstance(c, dict)]
        def _key(c):
            cid = c.get('id')
            try:
                cid_int = int(cid) if cid is not None else 0
            except Exception:
                cid_int = 0
            return (str(c.get('created_at') or ''), cid_int)
        shaped.sort(key=_key)
        return {'comments': shaped}
    if action == 'create_comment':
        auth, auth_err = _verify_token(inputs, transport)
        if auth_err:
            return _err(401, 'unauthorized')
        task_id = _parse_task_id(inputs)
        if task_id is None:
            return _err(404, 'task not found')
        task, err = _check_membership(transport, task_id, auth)
        if err:
            return err
        body = inputs.get('body')
        if not isinstance(body, str) or not body.strip():
            return _err(400, 'body is required')
        try:
            res = transport['call_db']('db/comments', 'create_comment', {'task_id': task_id, 'user_id': auth['user_id'], 'body': body})
        except Exception:
            return _err(500, 'internal error')
        if isinstance(res, dict) and res.get('error'):
            return _err(500, str(res['error']))
        fallback = {'task_id': task_id, 'user_id': auth['user_id'], 'body': body}
        if isinstance(res, dict) and isinstance(res.get('comment'), dict):
            shaped = _shape_comment(res['comment'], fallback)
            if shaped.get('id') is None and res.get('id') is not None:
                shaped['id'] = res['id']
        elif isinstance(res, dict):
            shaped = _shape_comment(res, fallback)
            if shaped.get('id') is None and res.get('id') is not None:
                shaped['id'] = res['id']
        else:
            shaped = _shape_comment({}, fallback)
        if shaped.get('task_id') is None:
            shaped['task_id'] = task_id
        if shaped.get('user_id') is None:
            shaped['user_id'] = auth['user_id']
        if shaped.get('body') is None:
            shaped['body'] = body
        return {'_response': {'status': 201}, 'id': shaped.get('id'), 'task_id': shaped.get('task_id'), 'user_id': shaped.get('user_id'), 'body': shaped.get('body'), 'created_at': shaped.get('created_at')}
    return _err(404, 'not found')
