import os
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


def _get_secret():
    for name in ('JWT_SECRET', 'AUTH_SECRET', 'SECRET_KEY', 'JWT_SIGNING_KEY', 'TOKEN_SECRET', 'AUTH_JWT_SECRET'):
        v = os.environ.get(name)
        if v:
            return v
    return None


def _extract_token(inputs, transport):
    # Search common locations for Authorization header / token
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
        # nested params/headers containers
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
    secret = _get_secret()
    if not secret:
        return None, 'missing token'
    parts = token.split('.')
    if len(parts) != 3:
        return None, 'invalid token'
    try:
        header = json.loads(_b64url_decode(parts[0]))
        payload = json.loads(_b64url_decode(parts[1]))
        signature = _b64url_decode(parts[2])
    except Exception:
        return None, 'invalid token'
    if not isinstance(header, dict) or header.get('alg') not in (None, 'HS256'):
        return None, 'invalid token'
    signing_input = (parts[0] + '.' + parts[1]).encode()
    expected = hmac.new(secret.encode(), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, signature):
        return None, 'invalid token'
    exp = payload.get('exp') if isinstance(payload, dict) else None
    if exp is not None:
        try:
            if int(exp) < int(time.time()):
                return None, 'token expired'
        except Exception:
            return None, 'invalid token'
    if not isinstance(payload, dict):
        return None, 'invalid token'
    sub = payload.get('sub')
    if sub is None:
        sub = payload.get('user_id') or payload.get('id')
    try:
        user_id = int(sub)
    except Exception:
        return None, 'invalid token'
    role = payload.get('role') or ''
    return {'user_id': user_id, 'role': str(role), 'payload': payload}, None


def _err(status, message):
    return {'error': message, '_response': {'status': status, 'body': {'error': message}}}


def _call_db(transport, table, action, payload):
    call = transport.get('call_db') if isinstance(transport, dict) else None
    if call is None:
        raise RuntimeError('call_db unavailable')
    try:
        return call(table, action, payload)
    except Exception:
        # Fallback to db/<table> naming if short name rejected
        alt = table if table.startswith('db/') else 'db/' + table
        if alt != table:
            return call(alt, action, payload)
        raise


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
        # Reject floats/bools and non-integer strings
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
    # Returns (task, error_response_or_None)
    try:
        res = _call_db(transport, 'tasks', 'get_task_by_id', {'id': task_id})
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
        mres = _call_db(transport, 'memberships', 'get_membership', {'project_id': project_id, 'user_id': auth['user_id']})
    except Exception:
        return None, _err(403, 'forbidden')
    if not isinstance(mres, dict) or not mres.get('found'):
        return None, _err(403, 'forbidden')
    return task, None


def _shape_comment(c, fallback=None):
    fallback = fallback or {}
    if not isinstance(c, dict):
        c = {}
    return {
        'id': c.get('id', fallback.get('id')),
        'task_id': c.get('task_id', fallback.get('task_id')),
        'user_id': c.get('user_id', fallback.get('user_id')),
        'body': c.get('body', fallback.get('body')),
        'created_at': c.get('created_at', fallback.get('created_at')),
    }


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    # Infer action from method/path if not explicit (best effort, explicit takes precedence)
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
            res = _call_db(transport, 'comments', 'list_comments_by_task', {'task_id': task_id})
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
        body = body.strip() if False else body
        # Preserve original body but ensure non-empty after strip check above
        try:
            res = _call_db(transport, 'comments', 'create_comment', {'task_id': task_id, 'user_id': auth['user_id'], 'body': body})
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
        # Fill missing fields from request/auth
        if shaped.get('task_id') is None:
            shaped['task_id'] = task_id
        if shaped.get('user_id') is None:
            shaped['user_id'] = auth['user_id']
        if shaped.get('body') is None:
            shaped['body'] = body
        return {'_response': {'status': 201}, 'id': shaped.get('id'), 'task_id': shaped.get('task_id'), 'user_id': shaped.get('user_id'), 'body': shaped.get('body'), 'created_at': shaped.get('created_at')}
    return _err(404, 'not found')
