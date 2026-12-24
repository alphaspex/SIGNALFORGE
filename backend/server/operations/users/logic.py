import hashlib
import os
from datetime import datetime, timezone


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    # Direct fields
    for key in ('Authorization', 'authorization', 'token', 'access_token'):
        val = inputs.get(key)
        if isinstance(val, str) and val.strip():
            v = val.strip()
            if v.lower().startswith('bearer '):
                return v[7:].strip() or None
            if key in ('token', 'access_token'):
                return v
            return v
    # Headers dict (case-insensitive)
    headers = inputs.get('headers')
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == 'authorization' and isinstance(v, str) and v.strip():
                val = v.strip()
                if val.lower().startswith('bearer '):
                    return val[7:].strip() or None
                return val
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
    # Fallback lexicographic comparison with ISO now
    now_iso = now.isoformat().replace('+00:00', 'Z')
    return not (expires_at.strip() > now_iso)


def _err(status, message):
    return {'error': message, '_response': {'status': status, 'body': {'error': message}}}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    action = transport.get('action') if isinstance(transport, dict) else None
    if not action:
        action = inputs.get('action')
    # Only users_list supported; default to users_list when action missing for route dispatch
    if action not in (None, '', 'users_list'):
        return _err(404, 'not found')
    try:
        token = _extract_token(inputs)
        if not token:
            return _err(401, 'unauthorized')
        token_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
        # Authenticate session
        try:
            sess_res = transport['call_db']('db/sessions', 'get_by_token_hash', {'token_hash': token_hash})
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
            user_res = transport['call_db']('db/users', 'get_by_id', {'id': user_id})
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
            list_res = transport['call_db']('db/users', 'list_users', {})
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
