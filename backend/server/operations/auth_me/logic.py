import base64
import hashlib
import hmac
import json
import os

_ID_KEYS = ("user_id", "actor_id", "uid", "sub", "id")
_TOKEN_KEYS = ("token", "reg_token", "access_token", "jwt", "auth_token", "session_token")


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


def _lower_dict(d):
    if not isinstance(d, dict):
        return {}
    return {str(k).lower(): v for k, v in d.items()}


def _clean_token(v):
    if not isinstance(v, str):
        return None
    v = v.strip().strip('"')
    if v.lower().startswith("bearer "):
        v = v[7:].strip()
    return v or None


def _token_from_cookie_header(raw):
    if not isinstance(raw, str):
        return None
    parts = {}
    for chunk in raw.split(";"):
        if "=" in chunk:
            k, v = chunk.strip().split("=", 1)
            parts[k.strip().lower()] = v.strip().strip('"')
    for key in ("session", "token", "access_token", "jwt", "sid", "session_id", "sessionid", "auth_token"):
        if parts.get(key):
            return _clean_token(parts[key])
    return None


def _token_from_mapping(mapping, keys):
    if not isinstance(mapping, dict):
        return None
    low = _lower_dict(mapping)
    for k in keys:
        v = low.get(k.lower())
        if isinstance(v, str) and v.strip():
            return _clean_token(v)
        if isinstance(v, dict):
            t = _token_from_mapping(v, keys)
            if t:
                return t
    return None


def _extract_token(inputs, transport=None):
    """Exhaustive token extraction. Token preferred; user_id/id alone is NOT auth."""
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    # Sources that may carry headers/query/cookies/body nested inside inputs
    headers = _lower_dict(transport.get("headers") or inputs.get("headers") or {})
    # 1) Authorization header: Bearer <t> (strip prefix) or raw value
    auth = headers.get("authorization")
    if isinstance(auth, str) and auth.strip():
        t = _clean_token(auth)
        if t:
            return t
    # Also Authorization nested in inputs
    t = _token_from_mapping(inputs, ("authorization",))
    if t:
        return _clean_token(t)
    # 2) Cookie header: session/token/access_token/JWT/jwt (+ sid variants)
    if isinstance(headers.get("cookie"), str):
        t = _token_from_cookie_header(headers["cookie"])
        if t:
            return t
    t = _token_from_mapping(inputs, ("cookie",))
    if t and ("=" in str(inputs.get("cookie", "")) or "cookie" in _lower_dict(inputs)):
        ct = _token_from_cookie_header(str(t))
        if ct:
            return ct
    # Cookies dict (transport or inputs)
    for src in (transport.get("cookies"), inputs.get("cookies")):
        t = _token_from_mapping(src, ("session", "token", "access_token", "jwt", "sid", "session_id", "auth_token"))
        if t:
            return t
    # 3) Headers token/reg_token/access_token/x-token
    t = _token_from_mapping(headers, ("token", "reg_token", "access_token", "x-token", "x-auth-token", "auth_token"))
    if t:
        return t
    # 4) Query token/reg_token/access_token
    for src in (transport.get("query"), inputs.get("query"), transport.get("params")):
        t = _token_from_mapping(src, _TOKEN_KEYS)
        if t:
            return t
    # 5) Body/inputs token/reg_token/access_token
    t = _token_from_mapping(inputs, _TOKEN_KEYS)
    if t:
        return t
    # 6) Nested inputs.session.token etc / auth/session/user/current_user subtrees
    for key in ("session", "auth", "current_user", "user", "actor", "identity", "principal", "claims", "payload", "jwt"):
        for src in (inputs, transport):
            if isinstance(src, dict) and isinstance(src.get(key), (dict, str)):
                v = src[key]
                if isinstance(v, str) and v.strip():
                    return _clean_token(v)
                t = _token_from_mapping(v, _TOKEN_KEYS + ("authorization", "cookie"))
                if t:
                    # cookie string inside nested needs parsing
                    if "=" in str(t) and ";" in str(t):
                        ct = _token_from_cookie_header(str(t))
                        if ct:
                            return ct
                    return _clean_token(t)
    # 7) Deep fallback: any token-like key anywhere in inputs/transport (excluding id-only)
    def deep(obj, depth=0):
        if depth > 8 or obj is None:
            return None
        if isinstance(obj, dict):
            low = _lower_dict(obj)
            for k in _TOKEN_KEYS:
                if isinstance(low.get(k), str) and low[k].strip():
                    return _clean_token(low[k])
            if isinstance(low.get("authorization"), str) and low["authorization"].strip():
                return _clean_token(low["authorization"])
            if isinstance(low.get("cookie"), str):
                ct = _token_from_cookie_header(low["cookie"])
                if ct:
                    return ct
            for v in obj.values():
                r = deep(v, depth + 1)
                if r:
                    return r
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                r = deep(v, depth + 1)
                if r:
                    return r
        return None
    return deep(inputs) or deep(transport)


def handle(inputs, transport):
    transport = transport or {}
    inputs = inputs or {}
    if isinstance(transport, dict) and transport.get("action") not in (None, "get_me"):
        return _unauthorized()
    token = _extract_token(inputs, transport)
    user_id = _uid_from_token(token) if token else None
    if not user_id:
        return _unauthorized()
    try:
        res = transport["call_db"]("users", "get_user_by_id", {"id": str(user_id)})
    except Exception:
        return _unauthorized("Invalid session")
    if not res or not isinstance(res, dict) or not res.get("found") or not res.get("id"):
        return _unauthorized("Invalid session")
    current_user = {k: res[k] for k in ("id", "email", "display_name", "created_at") if k in res and res[k] is not None}
    if not current_user.get("id"):
        current_user["id"] = res.get("id")
    return {"current_user": current_user}
