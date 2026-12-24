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
    for key in ('Authorization', 'authorization', 'token', 'access_token'):
        t = _clean_token(d.get(key))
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
    t = _token_from_direct(inputs)
    if t:
        return t
    t = _token_from_headers(inputs.get('headers'))
    if t:
        return t
    body = inputs.get('body')
    if isinstance(body, dict):
        t = _token_from_direct(body)
        if t:
            return t
        t = _token_from_headers(body.get('headers'))
        if t:
            return t
    for container in (inputs, body if isinstance(body, dict) else None):
        if isinstance(container, dict):
            for key in ('raw_token', 'rawToken'):
                t = _clean_token(container.get(key))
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
    return {'error': message, '_response': {'status': status, 'body': {'error': message}}}


def _call_db(transport, table, action, payload):
    # Canonical bare name first ('sessions'/'users'); framework dispatcher
    # prefixes 'db/' again (live doubled 'db/db/' error), so bare is canonical.
    # On TypeError or RuntimeError containing 'is not loaded', try audited
    # alternate prefixed shape 'db/<table>'. Other errors propagate unchanged
    # so callers preserve existing 401/500 mapping; do not swallow into success.
    try:
        return transport['call_db'](table, action, payload)
    except TypeError:
        alt = table if table.startswith('db/') else 'db/' + table
        return transport['call_db'](alt, action, payload)
    except RuntimeError as e:
        if 'is not loaded' not in str(e):
            raise
        alt = table if table.startswith('db/') else 'db/' + table
        return transport['call_db'](alt, action, payload)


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
        return {'items': items, '_response': {'status': 200, 'body': {'items': items}}}
    except Exception:
        return _err(500, 'internal server error')
