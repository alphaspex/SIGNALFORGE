import base64
import hashlib
import hmac
import json
import os


def _unauthorized(msg="Unauthorized"):
    return {"_response": {"status": 401, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _secret():
    for k in ("SESSION_SECRET", "AUTH_SECRET", "SECRET_KEY", "JWT_SECRET", "SESSION_KEY"):
        v = os.environ.get(k)
        if v:
            return v.encode()
    return None


def _b64d(s):
    s = s.strip()
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s.encode())


def _user_id_from_token(token):
    if not token or not isinstance(token, str):
        return None
    token = token.strip()
    secret = _secret()
    # JWT: header.payload.signature
    if token.count(".") == 2:
        head, payload, sig = token.split(".")
        if secret:
            exp = hmac.new(secret, f"{head}.{payload}".encode(), hashlib.sha256).digest()
            exp_b64 = base64.urlsafe_b64encode(exp).rstrip(b"=").decode()
            if not hmac.compare_digest(exp_b64, sig):
                return None
        try:
            data = json.loads(_b64d(payload))
            return str(data.get("user_id") or data.get("id") or data.get("sub") or "") or None
        except Exception:
            return None
    # Signed "payload.signature" (payload may be user_id or base64 JSON)
    if "." in token:
        payload, sig = token.rsplit(".", 1)
        if secret:
            exp = hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()
            exp2 = base64.urlsafe_b64encode(hmac.new(secret, payload.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
            if not (hmac.compare_digest(exp, sig) or hmac.compare_digest(exp2, sig)):
                return None
        token = payload
    # JSON payload
    if token.startswith("{"):
        try:
            data = json.loads(token)
            return str(data.get("user_id") or data.get("id") or data.get("sub") or "") or None
        except Exception:
            return None
    # Base64 JSON payload
    try:
        decoded = _b64d(token).decode()
        if decoded.startswith("{"):
            data = json.loads(decoded)
            return str(data.get("user_id") or data.get("id") or data.get("sub") or "") or None
        if decoded.strip():
            return decoded.strip()
    except Exception:
        pass
    return token or None


def _resolve_user_id(transport):
    # Direct session/user injected by engine (auth=required)
    for key in ("session", "current_user", "user", "auth"):
        v = transport.get(key)
        if isinstance(v, dict):
            uid = v.get("user_id") or v.get("id") or v.get("sub")
            if uid:
                return str(uid)
        elif isinstance(v, str) and v:
            uid = _user_id_from_token(v)
            if uid:
                return uid
    for key in ("user_id", "uid"):
        if transport.get(key):
            return str(transport[key])
    params = transport.get("params") or {}
    if isinstance(params, dict):
        for key in ("user_id", "uid"):
            if params.get(key):
                return str(params[key])
    headers = transport.get("headers") or {}
    # headers may be dict with lowercase keys
    lower = {str(k).lower(): v for k, v in headers.items()} if isinstance(headers, dict) else {}
    for key in ("x-user-id", "x-user", "x-session-user-id", "x-auth-user-id"):
        if lower.get(key):
            return str(lower[key])
    auth = lower.get("authorization") or ""
    if isinstance(auth, str) and auth.lower().startswith("bearer "):
        uid = _user_id_from_token(auth[7:].strip())
        if uid:
            return uid
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for key in ("sid", "session", "session_id", "sessionid", "auth_token", "token", "access_token"):
            if cookies.get(key):
                uid = _user_id_from_token(str(cookies[key]))
                if uid:
                    return uid
                return None  # present but invalid signed token
    # Raw cookie header fallback
    raw = lower.get("cookie") or ""
    if raw:
        parts = {}
        for chunk in str(raw).split(";"):
            if "=" in chunk:
                k, v = chunk.strip().split("=", 1)
                parts[k.strip()] = v.strip().strip('"')
        for key in ("sid", "session", "session_id", "auth_token", "token"):
            if parts.get(key):
                return _user_id_from_token(parts[key])
    return None


def handle(inputs, transport):
    user_id = _resolve_user_id(transport or {})
    if not user_id:
        return _unauthorized()
    try:
        res = transport["call_db"]("users", "get_user_by_id", {"id": user_id})
    except Exception:
        return _unauthorized("Invalid session")
    if not res or not res.get("found") or not res.get("id"):
        return _unauthorized("Invalid session")
    current_user = {k: v for k, v in res.items() if k not in ("password_hash", "found")}
    return {"current_user": current_user}
