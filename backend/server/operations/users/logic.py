import hashlib
import os
from datetime import datetime, timezone


def _clean_token(val):
    if not isinstance(val, str):
        return None
    v = val.strip()
    if not v:
        return None
    if v.lower().startswith('bearer '):
        v = v[7:].strip()
    return v or None


def _token_from_direct(d):
    if not isinstance(d, dict):
        return None
    # Exact keys first, then case-insensitive keys
    for key in ('Authorization', 'authorization', 'token', 'access_token'):
        t = _clean_token(d.get(key))
        if t:
            return t
    for k, v in d.items():
        if isinstance(k, str) and k.lower() in ('authorization', 'token', 'access_token'):
            t = _clean_token(v)
            if t:
                return t
    return None


def _token_from_headers(headers):
    if not isinstance(headers, dict):
        return None
    for k, v in headers.items():
        if isinstance(k, str) and k.lower() == 'authorization':
            t = _clean_token(v)
            if t:
                return t
    return None


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    # BFS over top-level and nested body/data/params/request/payload/headers
    queue = [inputs]
    seen = set()
    while queue:
        cur = queue.pop(0)
        if not isinstance(cur, dict):
            continue
        cid = id(cur)
        if cid in seen:
            continue
        seen.add(cid)
        t = _token_from_direct(cur)
        if t:
            return t
        t = _token_from_headers(cur.get('headers'))
        if t:
            return t
        # headers dict itself case-insensitive
        headers = cur.get('headers')
        if isinstance(headers, dict):
            t = _token_from_headers(headers)
            if t:
                return t
            queue.append(headers)
        for key in ('body', 'data', 'params', 'request', 'payload', 'headers'):
            v = cur.get(key)
            if isinstance(v, dict):
                queue.append(v)
        # Also any other nested dicts (e.g. nested headers containers)
        for v in cur.values():
            if isinstance(v, dict) and v not in queue:
                # Only enqueue dicts that might contain token/headers to avoid loops; seen guard handles cycles
                queue.append(v)
        for key in ('raw_token', 'rawToken'):
            t = _clean_token(cur.get(key))
            if t:
                return t
    return None


def _parse_iso(value):
    if not isinstance(value, str) or not value.strip():
        return None
    s = value.strip()
    try:
        if s.endswith('Z'):
            s = s[:-1] + '+00:00'
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _is_expired(expires_at):
    if not expires_at or not isinstance(expires_at, str) or not expires_at.strip():
        return True
    now = datetime.now(timezone.utc)
    exp_dt = _parse_iso(expires_at)
    if exp_dt is not None:
        return not (exp_dt > now)
    now_iso = now.isoformat().replace('+00:00', 'Z')
    return not (expires_at.strip() > now_iso)


def _err(status, message):
    return {'items': [], 'error': message, 'status': status}


def _call_db(transport, table, action, payload):
    # Robust identical to operations/auth: try bare table then 'db/<table>'
    # on ANY exception, trying both transport['call_db'] signatures used by
    # auth (positional (table, action, payload) and alternate dict/keyword
    # forms) before giving up. Only raise after all forms fail.
    call = transport['call_db']
    alt = table if table.startswith('db/') else 'db/' + table
    bare = table[3:] if table.startswith('db/') else table
    tables = []
    for t in (bare, alt):
        if t not in tables:
            tables.append(t)
    attempts = []
    for tbl in tables:
        attempts.append(lambda tbl=tbl: call(tbl, action, payload))
    for tbl in tables:
        merged = {'action': action}
        if isinstance(payload, dict):
            merged.update(payload)
        attempts.append(lambda tbl=tbl, merged=merged: call(tbl, merged))
    for tbl in tables:
        attempts.append(lambda tbl=tbl: call(tbl, action, payload=payload))
    last_exc = None
    for fn in attempts:
        try:
            return fn()
        except Exception as e:
            last_exc = e
            continue
    if last_exc is not None:
        raise last_exc
    raise RuntimeError('call_db unavailable')


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = transport.get('action') if isinstance(transport, dict) else None
    if not action:
        action = inputs.get('action')
    if action not in (None, '', 'users_list'):
        return _err(404, 'not found')
    try:
        token = _extract_token(inputs)
        if not token:
            return _err(401, 'unauthorized')
        token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
        try:
            sess_res = _call_db(transport, 'sessions', 'get_by_token_hash', {'token_hash': token_hash})
        except Exception:
            return _err(401, 'unauthorized')
        if not isinstance(sess_res, dict):
            return _err(401, 'unauthorized')
        session = sess_res.get('session')
        if not session or not isinstance(session, dict):
            return _err(401, 'unauthorized')
        if _is_expired(session.get('expires_at')):
            return _err(401, 'unauthorized')
        user_id = session.get('user_id')
        if user_id is None:
            return _err(401, 'unauthorized')
        try:
            user_res = _call_db(transport, 'users', 'get_by_id', {'id': user_id})
        except Exception:
            return _err(401, 'unauthorized')
        if not isinstance(user_res, dict):
            return _err(401, 'unauthorized')
        user = user_res.get('user')
        if not user or not isinstance(user, dict):
            return _err(401, 'unauthorized')
        if user.get('role') != 'admin':
            return _err(403, 'forbidden')
        try:
            list_res = _call_db(transport, 'users', 'list_users', {})
        except Exception:
            return _err(500, 'internal server error')
        if not isinstance(list_res, dict):
            return _err(500, 'internal server error')
        users = list_res.get('users')
        if users is None:
            users = list_res.get('items') or list_res.get('rows') or []
        if not isinstance(users, list):
            users = []
        items = []
        for row in users:
            if not isinstance(row, dict):
                continue
            items.append({'id': row.get('id'), 'name': row.get('name'), 'email': row.get('email'), 'role': row.get('role')})
        return {'items': items, 'status': 200}
    except Exception:
        return _err(500, 'internal server error')
