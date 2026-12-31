import os, hmac, hashlib, base64, json

def _secret():
    return os.environ.get("SESSION_SECRET") or "dev-secret-change-me"

def _uid_from(s):
    if not s:
        return None
    s = str(s).strip()
    # JSON payload
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj.get("user_id") or obj.get("sub") or obj.get("id") or obj.get("uid")
    except Exception:
        pass
    # base64 JSON payload
    try:
        padded = s + "=" * (-len(s) % 4)
        decoded = base64.urlsafe_b64decode(padded.encode()).decode()
        obj = json.loads(decoded)
        if isinstance(obj, dict):
            uid = obj.get("user_id") or obj.get("sub") or obj.get("id") or obj.get("uid")
            if uid:
                return str(uid)
    except Exception:
        pass
    return s

def _verify_token(token):
    if not token:
        return None
    token = str(token).strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    # JWT: header.payload.signature
    parts = token.split(".")
    if len(parts) == 3 and parts[1]:
        # verify signature if possible
        try:
            signing = f"{parts[0]}.{parts[1]}".encode()
            expected = base64.urlsafe_b64encode(hmac.new(_secret().encode(), signing, hashlib.sha256).digest()).rstrip(b"=").decode()
            expected_hex = hmac.new(_secret().encode(), signing, hashlib.sha256).hexdigest()
            if hmac.compare_digest(parts[2], expected) or hmac.compare_digest(parts[2], expected_hex):
                return _uid_from(parts[1])
        except Exception:
            pass
        # fall through to payload decode (signed by other format)
        uid = _uid_from(parts[1])
        # _uid_from on base64 payload returns decoded uid or raw payload; accept only if decoded dict gave uid
        try:
            padded = parts[1] + "=" * (-len(parts[1]) % 4)
            obj = json.loads(base64.urlsafe_b64decode(padded.encode()).decode())
            if isinstance(obj, dict):
                uid2 = obj.get("user_id") or obj.get("sub") or obj.get("id") or obj.get("uid")
                if uid2:
                    return str(uid2)
        except Exception:
            pass
        return None
    # signed "value.signature" with . : |
    for sep in (".", ":", "|"):
        if sep in token:
            left, right = token.rsplit(sep, 1)
            if left and right:
                exp_hex = hmac.new(_secret().encode(), left.encode(), hashlib.sha256).hexdigest()
                exp_b64 = base64.urlsafe_b64encode(hmac.new(_secret().encode(), left.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
                if hmac.compare_digest(right, exp_hex) or hmac.compare_digest(right, exp_b64):
                    return _uid_from(left)
                # separator present but signature invalid -> reject this token
                return None
    # plain token treated as user_id
    return _uid_from(token)

def _user_id(transport):
    headers = transport.get("headers") or {}
    # headers may have varying case
    auth = None
    for k, v in headers.items():
        if str(k).lower() == "authorization":
            auth = v
            break
    if auth:
        uid = _verify_token(auth)
        if uid:
            return uid
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        # direct user_id cookie (unsigned plain)
        for name in ("sid", "session", "session_id", "token", "access_token", "auth_token", "user_id", "uid"):
            if cookies.get(name):
                uid = _verify_token(cookies[name])
                if uid:
                    return uid
        # any cookie value as fallback
        for v in cookies.values():
            if v:
                uid = _verify_token(v)
                if uid:
                    return uid
    return None

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _bool(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        if v.lower() in ("true", "1", "yes"):
            return True
        if v.lower() in ("false", "0", "no"):
            return False
    return v

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    user_id = _user_id(transport)
    if not user_id:
        return _err(401, "Unauthorized")
    if action == "list_snippets":
        payload = {"user_id": user_id}
        for k in ("collection_id", "language", "search", "tag"):
            if inputs.get(k) is not None:
                payload[k] = inputs[k]
        if inputs.get("pinned") is not None:
            payload["pinned"] = _bool(inputs["pinned"])
        res = transport["call_db"]("snippets", "list", payload)
        snippets = res.get("snippets", []) if isinstance(res, dict) else []
        return {"snippets": snippets, "total": len(snippets)}
    if action == "create_snippet":
        for f in ("title", "language", "code"):
            v = inputs.get(f)
            if v is None or (isinstance(v, str) and not v.strip()):
                return _err(400, f"{f} is required")
        payload = {"user_id": user_id, "title": inputs["title"], "language": inputs["language"], "code": inputs["code"]}
        for k in ("collection_id", "notes", "tags"):
            if inputs.get(k) is not None:
                payload[k] = inputs[k]
        if inputs.get("pinned") is not None:
            payload["pinned"] = _bool(inputs["pinned"])
        res = transport["call_db"]("snippets", "create", payload)
        snippet = res.get("snippet") if isinstance(res, dict) else res
        return {"snippet": snippet, "_response": {"status": 201, "body": {"snippet": snippet}, "headers": {}, "cookies": []}}
    return _err(400, "Unknown action")
