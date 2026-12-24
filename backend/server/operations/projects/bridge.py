import os
import hashlib
from datetime import datetime, timezone

# CORS restricted to FRONTEND_ORIGIN env only (no wildcard)
CORS = {
    "allowed_origin_env": "FRONTEND_ORIGIN",
    "allowed_methods": ["GET", "POST", "DELETE"],
    "allowed_headers": ["Authorization", "Content-Type"],
    "allow_wildcard": False,
}


def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    candidates = []
    headers = inputs.get("headers")
    if isinstance(headers, dict):
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == "authorization" and isinstance(v, str):
                candidates.append(v)
    for key in ("Authorization", "authorization"):
        v = inputs.get(key)
        if isinstance(v, str):
            candidates.append(v)
    body = inputs.get("body")
    if isinstance(body, dict):
        bh = body.get("headers")
        if isinstance(bh, dict):
            for k, v in bh.items():
                if isinstance(k, str) and k.lower() == "authorization" and isinstance(v, str):
                    candidates.append(v)
        for key in ("Authorization", "authorization"):
            v = body.get(key)
            if isinstance(v, str):
                candidates.append(v)
    token = inputs.get("token")
    if isinstance(token, str):
        candidates.append(token)
    if isinstance(body, dict):
        bt = body.get("token")
        if isinstance(bt, str):
            candidates.append(bt)
    for cand in candidates:
        if not isinstance(cand, str) or not cand.strip():
            continue
        s = cand.strip()
        if s.lower().startswith("bearer "):
            s = s[7:].strip()
        elif s.lower() == "bearer":
            continue
        if s:
            return s
    return None


def _get_body(inputs):
    if isinstance(inputs, dict):
        body = inputs.get("body")
        if isinstance(body, dict):
            return body
    return {}


def _get_params(inputs):
    if isinstance(inputs, dict):
        params = inputs.get("params")
        if isinstance(params, dict):
            return params
    return {}


def _get_query(inputs):
    if isinstance(inputs, dict):
        query = inputs.get("query")
        if isinstance(query, dict):
            return query
    return {}


def _is_expired(session):
    if not isinstance(session, dict):
        return False
    exp = None
    for k in ("expires_at", "expires", "expiry", "valid_until", "expire_at"):
        if session.get(k) is not None:
            exp = session.get(k)
            break
    if exp is None:
        return False
    try:
        if isinstance(exp, (int, float)):
            return float(exp) < datetime.now(timezone.utc).timestamp()
        s = str(exp).strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt < datetime.now(timezone.utc)
    except Exception:
        return False


def _resolve_user(inputs, transport):
    if isinstance(inputs, dict) and isinstance(inputs.get("_auth_user"), dict):
        return inputs.get("_auth_user")
    token = _extract_token(inputs)
    if not token:
        return None
    if transport and isinstance(transport, dict) and callable(transport.get("call_db")):
        try:
            token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            result = transport['call_db']('db/sessions', 'get_by_token_hash', {'token_hash': token_hash})
            if not result or not isinstance(result, dict):
                return None
            if _is_expired(result):
                return None
            user = result.get("user") if isinstance(result.get("user"), dict) else None
            if user:
                if isinstance(inputs, dict):
                    inputs["_auth_user"] = user
                return user
            uid = result.get("user_id")
            if uid is None and result.get("email"):
                if isinstance(inputs, dict):
                    inputs["_auth_user"] = result
                return result
            if uid is None:
                return None
            try:
                user2 = transport['call_db']('db/users', 'get_by_id', {'id': uid})
            except Exception:
                return None
            if isinstance(user2, dict) and user2:
                if isinstance(inputs, dict):
                    inputs["_auth_user"] = user2
                return user2
            return None
        except Exception:
            return None
    return None


def require_auth(inputs, transport):
    token = _extract_token(inputs)
    if not token:
        return (False, "401: authentication required")
    if transport and isinstance(transport, dict) and callable(transport.get("call_db")):
        user = _resolve_user(inputs, transport)
        if not user:
            return (False, "401: unauthenticated")
    return (True, "")


def require_admin(inputs, transport):
    ok, err = require_auth(inputs, transport)
    if not ok:
        return (False, err)
    user = _resolve_user(inputs, transport)
    if isinstance(user, dict):
        role = user.get("role") or user.get("user_role") or ""
        is_admin = user.get("is_admin")
        if is_admin is True or (isinstance(role, str) and role.lower() == "admin"):
            return (True, "")
        if "role" not in user and "is_admin" not in user and "user_role" not in user:
            return (True, "")
        return (False, "403: admin only")
    return (True, "")


def validate_project_id(inputs, transport):
    params = _get_params(inputs)
    raw = params.get("id")
    if raw is None and isinstance(inputs, dict):
        raw = inputs.get("id")
    try:
        val = int(raw)
    except Exception:
        return (False, "400: id must be positive int")
    if val <= 0:
        return (False, "400: id must be positive int")
    return (True, "")


def validate_create_name(inputs, transport):
    body = _get_body(inputs)
    name = body.get("name")
    if name is None and isinstance(inputs, dict):
        name = inputs.get("name")
    if not isinstance(name, str) or not name.strip():
        return (False, "400: name must be non-empty string")
    return (True, "")


def validate_add_member(inputs, transport):
    ok, err = validate_project_id(inputs, transport)
    if not ok:
        return (False, err)
    body = _get_body(inputs)
    user_id = body.get("user_id", inputs.get("user_id") if isinstance(inputs, dict) else None)
    email = body.get("email", inputs.get("email") if isinstance(inputs, dict) else None)
    if user_id is not None:
        try:
            val = int(user_id)
        except Exception:
            return (False, "400: user_id must be positive int or email string")
        if val <= 0:
            return (False, "400: user_id must be positive int or email string")
        return (True, "")
    if isinstance(email, str) and email.strip() and "@" in email:
        return (True, "")
    return (False, "400: user_id positive int or email required")


def validate_remove_member(inputs, transport):
    ok, err = validate_project_id(inputs, transport)
    if not ok:
        return (False, err)
    body = _get_body(inputs)
    query = _get_query(inputs)
    user_id = body.get("user_id")
    if user_id is None:
        user_id = query.get("user_id")
    if user_id is None and isinstance(inputs, dict):
        user_id = inputs.get("user_id")
    try:
        val = int(user_id)
    except Exception:
        return (False, "400: user_id must be positive int")
    if val <= 0:
        return (False, "400: user_id must be positive int")
    return (True, "")


RULES = [
    {"fn": "require_auth"},
]

OUTBOUND_BRIDGES = [
    "db/projects",
    "db/memberships",
    "db/users",
    "db/sessions",
    "db/tasks",
]

ROUTES = [
    {
        "path": "/api/projects",
        "method": "GET",
        "route_id": "projects_list",
        "action": "projects_list",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}],
    },
    {
        "path": "/api/projects",
        "method": "POST",
        "route_id": "projects_create",
        "action": "projects_create",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_create_name"}],
    },
    {
        "path": "/api/projects/:id/members",
        "method": "POST",
        "route_id": "projects_add_member",
        "action": "projects_add_member",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_add_member"}],
    },
    {
        "path": "/api/projects/:id/members",
        "method": "DELETE",
        "route_id": "projects_remove_member",
        "action": "projects_remove_member",
        "auth": "bearer",
        "rules": [{"fn": "require_auth"}, {"fn": "require_admin"}, {"fn": "validate_remove_member"}],
    },
]
