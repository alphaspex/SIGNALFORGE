import base64
import hashlib
import hmac
import json
import os

_ID_KEYS = ("user_id", "actor_id", "uid", "sub", "id")
_AUTH_KEYS = ("auth", "session", "current_user", "user", "actor", "identity", "principal", "claims", "payload", "jwt", "token")


def _unauthorized(msg="Unauthorized"):
    return {"_response": {"status": 401, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _secret():
    for k in ("SESSION_SECRET", "AUTH_SECRET", "SECRET_KEY", "JWT_SECRET", "SESSION_KEY"):
        v = os.environ.get(k)
        if v:
            return v.encode()
    return None


def _b64d(s):
    s = str(s).strip()
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s.encode())


def _uid_from_token(token):
    if not token or not isinstance(token, str):
        return None
    token = token.strip()
    if not token:
        return None
    secret = _secret()
    if token.count(".") == 2:
        head, payload, sig = token.split(".")
        if secret:
            exp = base64.urlsafe_b64encode(hmac.new(secret, f"{head}.{payload}".encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
            if not hmac.compare_digest(exp, sig):
                return None
        try:
            data = json.loads(_b64d(payload))
            if isinstance(data, dict):
                for k in _ID_KEYS:
                    if data.get(k):
                        return str(data[k])
            return None
        except Exception:
            return None
    if "." in token:
        payload, sig = token.rsplit(".", 1)
        if secret:
            exp = hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()
            exp2 = base64.urlsafe_b64encode(hmac.new(secret, payload.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
            if not (hmac.compare_digest(exp, sig) or hmac.compare_digest(exp2, sig)):
                return None
        token = payload
    if token.startswith("{"):
        try:
            data = json.loads(token)
            if isinstance(data, dict):
                for k in _ID_KEYS:
                    if data.get(k):
                        return str(data[k])
            return None
        except Exception:
            return None
    try:
        decoded = _b64d(token).decode()
        if decoded.startswith("{"):
            data = json.loads(decoded)
            if isinstance(data, dict):
                for k in _ID_KEYS:
                    if data.get(k):
                        return str(data[k])
            return None
        if decoded.strip():
            return decoded.strip()
    except Exception:
        pass
    return token or None


def _actor_id(obj, depth=0):
    """Exhaustive deep recursive search for an actor/user id."""
    if obj is None or depth > 12:
        return None
    if isinstance(obj, str):
        # Only treat strings as tokens when they look like tokens/ids handled by caller;
        # direct string values in auth contexts are parsed as tokens.
        return _uid_from_token(obj)
    if isinstance(obj, (int,)):
        return str(obj)
    if isinstance(obj, dict):
        # Direct id keys first (priority order)
        for k in _ID_KEYS:
            v = obj.get(k)
            if v and isinstance(v, (str, int)):
                # For generic 'id', accept only if dict looks auth-related or at top handled by caller;
                # here accept any id - caller searches auth subtrees first, then whole object.
                return str(v)
        # Nested auth/session/user/current_user etc first
        for k in _AUTH_KEYS:
            if k in obj:
                r = _actor_id(obj[k], depth + 1)
                if r:
                    return r
        # Token-like string fields
        for k in ("authorization", "cookie", "access_token", "auth_token", "session_token", "bearer"):
            if isinstance(obj.get(k), str) and obj[k]:
                r = _from_header_or_cookie_value(k, obj[k])
                if r:
                    return r
        # Deep search remaining values
        for v in obj.values():
            if isinstance(v, (dict, list)):
                r = _actor_id(v, depth + 1)
                if r:
                    return r
        return None
    if isinstance(obj, (list, tuple)):
        for v in obj:
            r = _actor_id(v, depth + 1)
            if r:
                return r
    return None


def _from_header_or_cookie_value(key, value):
    if not isinstance(value, str) or not value:
        return None
    low = key.lower()
    if low == "authorization":
        v = value.strip()
        if v.lower().startswith("bearer "):
            return _uid_from_token(v[7:].strip())
        return _uid_from_token(v)
    if low == "cookie":
        return _uid_from_cookie_header(value)
    return _uid_from_token(value)


def _uid_from_cookie_header(raw):
    parts = {}
    for chunk in str(raw).split(";"):
        if "=" in chunk:
            k, v = chunk.strip().split("=", 1)
            parts[k.strip().lower()] = v.strip().strip('"')
    for key in ("sid", "session", "session_id", "sessionid", "auth_token", "token", "access_token", "jwt"):
        if parts.get(key):
            r = _uid_from_token(parts[key])
            if r:
                return r
    return None


def _resolve_user_id(inputs, transport):
    # 1) Auth subtrees in transport, then inputs (deep)
    for source in (transport, inputs):
        if isinstance(source, dict):
            for k in _AUTH_KEYS + ("user_id", "actor_id", "uid", "sub"):
                if k in source:
                    r = _actor_id(source[k]) if not isinstance(source[k], dict) else _actor_id(source[k])
                    if r:
                        return r
    # 2) Headers (case-insensitive)
    headers = {}
    if isinstance(transport, dict):
        h = transport.get("headers") or {}
        if isinstance(h, dict):
            headers = {str(k).lower(): v for k, v in h.items()}
    for key in ("x-user-id", "x-actor-id", "x-user", "x-session-user-id", "x-auth-user-id", "x-uid"):
        if headers.get(key):
            return str(headers[key])
    if headers.get("authorization"):
        r = _from_header_or_cookie_value("authorization", str(headers["authorization"]))
        if r:
            return r
    if headers.get("cookie"):
        r = _uid_from_cookie_header(headers["cookie"])
        if r:
            return r
    # 3) Cookies dict
    cookies = transport.get("cookies") if isinstance(transport, dict) else None
    if isinstance(cookies, dict):
        for key in ("sid", "session", "session_id", "sessionid", "auth_token", "token", "access_token", "jwt"):
            if cookies.get(key):
                r = _uid_from_token(str(cookies[key]))
                if r:
                    return r
        r = _actor_id(cookies)
        if r:
            return r
    # 4) Params / query deep
    for src_key in ("params", "query"):
        v = transport.get(src_key) if isinstance(transport, dict) else None
        if v:
            r = _actor_id(v)
            if r:
                return r
    # 5) Exhaustive deep search of whole transport then inputs
    r = _actor_id(transport)
    if r:
        return r
    return _actor_id(inputs)


def handle(inputs, transport):
    transport = transport or {}
    inputs = inputs or {}
    if isinstance(transport, dict) and transport.get("action") not in (None, "get_me"):
        return _unauthorized()
    user_id = _resolve_user_id(inputs, transport)
    if not user_id:
        return _unauthorized()
    try:
        res = transport["call_db"]("users", "get_user_by_id", {"id": str(user_id)})
    except Exception:
        return _unauthorized("Invalid session")
    if not res or not isinstance(res, dict) or not res.get("found") or not res.get("id"):
        return _unauthorized("Invalid session")
    current_user = {k: v for k, v in res.items() if k not in ("password_hash", "found")}
    return {"current_user": current_user}
