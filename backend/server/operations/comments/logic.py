import hashlib
import os
from datetime import datetime, timezone


def _now():
    return datetime.now(timezone.utc)


def _parse_dt(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        s = str(value).strip()
        if not s:
            return None
        try:
            dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _err(status, message):
    return {"_response": {"status": status, "body": {"error": message}}, "error": message, "status": status}


def _ok(status, payload):
    result = dict(payload)
    result["_response"] = {"status": status, "body": payload}
    return result


def _call(transport, table, action, payload):
    fn = transport.get('call_db') if isinstance(transport, dict) else None
    if fn is None:
        raise RuntimeError('call_db unavailable')
    return fn(table, action, payload)


def _unwrap(result, *keys):
    if result is None:
        return None
    if isinstance(result, dict):
        for k in keys:
            if k in result and result[k] is not None:
                return result[k]
        return result
    return result


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    # direct fields
    for k in ('authorization', 'Authorization', 'token', 'access_token'):
        v = inputs.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    headers = inputs.get('headers') or inputs.get('header') or {}
    if isinstance(headers, dict):
        for k, v in headers.items():
            if str(k).lower() == 'authorization' and isinstance(v, str) and v.strip():
                return v.strip()
    # nested request-like
    for container_key in ('request', '_request', 'meta'):
        c = inputs.get(container_key)
        if isinstance(c, dict):
            h = c.get('headers') or {}
            if isinstance(h, dict):
                for k, v in h.items():
                    if str(k).lower() == 'authorization' and isinstance(v, str):
                        return v.strip()
            if isinstance(c.get('authorization'), str):
                return c.get('authorization').strip()
    return None


def _bearer_token(inputs):
    raw = _extract_token(inputs)
    if not raw:
        return None
    if raw.lower().startswith('bearer '):
        token = raw[7:].strip()
        return token or None
    return raw


def _extract_task_id(inputs):
    if not isinstance(inputs, dict):
        return None
    for src in (inputs, inputs.get('path_params') or {}, inputs.get('params') or {}, inputs.get('path') or {}, inputs.get('route_params') or {}):
        if isinstance(src, dict):
            for k in ('task_id', 'id'):
                v = src.get(k)
                if v is not None and str(v).strip() != '':
                    try:
                        return int(v)
                    except Exception:
                        pass
    # path string like /api/tasks/123/comments
    path = inputs.get('path') or inputs.get('url') or inputs.get('route') or ''
    if isinstance(path, str):
        parts = [p for p in path.split('/') if p]
        for i, p in enumerate(parts):
            if p == 'tasks' and i + 1 < len(parts):
                try:
                    return int(parts[i + 1])
                except Exception:
                    pass
    return None


def _extract_query(inputs):
    q = {}
    if isinstance(inputs, dict):
        for k in ('query', 'query_params', 'queryParams', 'params'):
            v = inputs.get(k)
            if isinstance(v, dict):
                q.update(v)
        # top-level page/limit if present
        for k in ('page', 'limit'):
            if k in inputs:
                q[k] = inputs[k]
    return q


def _parse_int(value, default):
    try:
        if value is None or (isinstance(value, str) and value.strip() == ''):
            return default
        return int(value)
    except Exception:
        return default


def _clean_comment(item):
    if not isinstance(item, dict):
        return None
    return {
        'id': item.get('id'),
        'task_id': item.get('task_id'),
        'user_id': item.get('user_id'),
        'body': item.get('body'),
        'created_at': item.get('created_at'),
    }


def _authenticate(inputs, transport):
    token = _bearer_token(inputs)
    if not token:
        return None, None, _err(401, 'unauthorized')
    token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
    try:
        sess_result = _call(transport, 'db/sessions', 'get_by_token_hash', {'token_hash': token_hash})
    except Exception:
        return None, None, _err(401, 'unauthorized')
    session = _unwrap(sess_result, 'session', 'item', 'row')
    if not session or not isinstance(session, dict):
        return None, None, _err(401, 'unauthorized')
    expires_at = session.get('expires_at')
    exp_dt = _parse_dt(expires_at)
    now = _now()
    if exp_dt is None:
        # If unparseable, compare string-wise as fallback; treat missing as expired
        if expires_at is None or str(expires_at) <= now.isoformat():
            return None, None, _err(401, 'unauthorized')
    else:
        if exp_dt <= now:
            return None, None, _err(401, 'unauthorized')
    user_id = session.get('user_id')
    if user_id is None:
        return None, None, _err(401, 'unauthorized')
    try:
        user_result = _call(transport, 'db/users', 'get_by_id', {'id': user_id})
    except Exception:
        return None, None, _err(401, 'unauthorized')
    user = _unwrap(user_result, 'user', 'item', 'row')
    if not user or not isinstance(user, dict):
        return None, None, _err(401, 'unauthorized')
    # Prefer user.id from row, fallback session user_id
    uid = user.get('id', user_id)
    try:
        uid = int(uid)
    except Exception:
        pass
    user = dict(user)
    user['id'] = uid
    return user, session, None


def _authorize_task(inputs, transport, user):
    task_id = _extract_task_id(inputs)
    if task_id is None:
        return None, None, _err(404, 'task not found')
    try:
        task_result = _call(transport, 'db/tasks', 'get_by_id', {'id': task_id})
    except Exception:
        return None, None, _err(404, 'task not found')
    task = _unwrap(task_result, 'task', 'item', 'row')
    if not task or not isinstance(task, dict):
        return None, None, _err(404, 'task not found')
    if user.get('role') != 'admin':
        project_id = task.get('project_id')
        try:
            member_result = _call(transport, 'db/memberships', 'is_member', {'user_id': user.get('id'), 'project_id': project_id})
        except Exception:
            return None, None, _err(403, 'forbidden')
        is_member = False
        if isinstance(member_result, bool):
            is_member = member_result
        elif isinstance(member_result, dict):
            if 'is_member' in member_result:
                is_member = bool(member_result.get('is_member'))
            elif 'member' in member_result:
                is_member = bool(member_result.get('member'))
            elif 'result' in member_result:
                is_member = bool(member_result.get('result'))
            elif 'ok' in member_result and len(member_result) <= 3:
                is_member = bool(member_result.get('ok'))
            else:
                is_member = False
        if not is_member:
            return None, None, _err(403, 'forbidden')
    return task, task_id, None


def _comments_list(inputs, transport):
    user, session, err = _authenticate(inputs, transport)
    if err:
        return err
    task, task_id, err = _authorize_task(inputs, transport, user)
    if err:
        return err
    query = _extract_query(inputs)
    page = _parse_int(query.get('page'), 1)
    if page < 1:
        page = 1
    limit = _parse_int(query.get('limit'), 20)
    if limit < 1:
        limit = 1
    if limit > 100:
        limit = 100
    offset = (page - 1) * limit
    try:
        result = _call(transport, 'db/comments', 'list_by_task', {'task_id': task_id, 'limit': limit, 'offset': offset})
    except Exception as e:
        return _err(500, str(e) or 'internal error')
    items_raw = []
    total = 0
    if isinstance(result, dict):
        items_raw = result.get('items') or result.get('rows') or result.get('comments') or []
        total = result.get('total', len(items_raw) if isinstance(items_raw, list) else 0)
    elif isinstance(result, list):
        items_raw = result
        total = len(result)
    try:
        total = int(total)
    except Exception:
        total = len(items_raw) if isinstance(items_raw, list) else 0
    items = []
    if isinstance(items_raw, list):
        for it in items_raw:
            cleaned = _clean_comment(it)
            if cleaned is not None:
                items.append(cleaned)
    payload = {'items': items, 'total': total, 'page': page, 'limit': limit}
    return _ok(200, payload)


def _comments_create(inputs, transport):
    user, session, err = _authenticate(inputs, transport)
    if err:
        return err
    task, task_id, err = _authorize_task(inputs, transport, user)
    if err:
        return err
    body_raw = None
    if isinstance(inputs, dict):
        b = inputs.get('body')
        if isinstance(b, dict):
            body_raw = b.get('body')
            if body_raw is None:
                body_raw = b.get('comment') or b.get('text')
        elif isinstance(b, str):
            body_raw = b
        if body_raw is None:
            body_raw = inputs.get('comment') or inputs.get('text')
    if not isinstance(body_raw, str) or body_raw.strip() == '':
        return _err(400, 'body is required')
    stripped = body_raw.strip()
    try:
        result = _call(transport, 'db/comments', 'create_comment', {'task_id': task_id, 'user_id': user.get('id'), 'body': stripped})
    except Exception as e:
        return _err(500, str(e) or 'internal error')
    item = None
    new_id = None
    if isinstance(result, dict):
        item = result.get('item') or result.get('comment') or result.get('row')
        new_id = result.get('id')
        if item is None and ('body' in result or 'task_id' in result):
            item = result
        if new_id is None and isinstance(item, dict):
            new_id = item.get('id')
    elif isinstance(result, int):
        new_id = result
    # Fetch full row if needed to populate created_at / fields
    if not isinstance(item, dict) or item.get('created_at') is None:
        fetch_id = new_id
        if isinstance(item, dict) and item.get('id') is not None:
            fetch_id = item.get('id')
        if fetch_id is not None:
            try:
                fetched = _call(transport, 'db/comments', 'get_by_id', {'id': fetch_id})
                fetched_item = _unwrap(fetched, 'item', 'comment', 'row')
                if isinstance(fetched_item, dict):
                    item = fetched_item
            except Exception:
                pass
    if isinstance(item, dict):
        cleaned = _clean_comment(item)
        # Fill defaults if db omitted some fields
        if cleaned.get('task_id') is None:
            cleaned['task_id'] = task_id
        if cleaned.get('user_id') is None:
            cleaned['user_id'] = user.get('id')
        if cleaned.get('body') is None:
            cleaned['body'] = stripped
        if cleaned.get('id') is None and new_id is not None:
            cleaned['id'] = new_id
        return _ok(201, cleaned)
    # Fallback construct from id
    cleaned = {'id': new_id, 'task_id': task_id, 'user_id': user.get('id'), 'body': stripped, 'created_at': None}
    return _ok(201, cleaned)


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    # Normalize action aliases
    if action in ('comments_list', 'list', 'list_comments', 'GET'):
        return _comments_list(inputs, transport)
    if action in ('comments_create', 'create', 'create_comment', 'POST'):
        return _comments_create(inputs, transport)
    # Infer from method if action missing
    method = str(inputs.get('method') or transport.get('method') or '').upper()
    if method == 'GET':
        return _comments_list(inputs, transport)
    if method == 'POST':
        return _comments_create(inputs, transport)
    if action is None:
        # Default to list for bare calls? Return 400 for unknown
        return _err(400, 'unknown action')
    return _err(400, 'unknown action')
