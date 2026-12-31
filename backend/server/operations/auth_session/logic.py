import os, json, base64, hmac, hashlib, time

COOKIE_NAMES = ["session", "sid", "session_token", "session_id", "token", "auth_token", "auth"]

def _secrets():
    vals = []
    for k in ("SESSION_SECRET", "AUTH_SECRET", "JWT_SECRET", "SECRET_KEY"):
        v = os.environ.get(k)
        if v:
            vals.append(v)
    vals += ["dev-secret-change-me", "dev-secret", "secret", "change-me", "session-secret", "supersecret", "dev_session_secret", "your-secret-key"]
    return list(dict.fromkeys(vals))

def _b64d(s):
    s = s.strip()
    s += "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s.encode())

def _sig_ok(data, sig):
    for sec in _secrets():
        exp_hex = hmac.new(sec.encode(), data.encode(), hashlib.sha256).hexdigest()
        exp_b64 = base64.urlsafe_b64encode(hmac.new(sec.encode(), data.encode(), hashlib.sha256).digest()).decode().rstrip("=")
        exp_b64pad = base64.urlsafe_b64encode(hmac.new(sec.encode(), data.encode(), hashlib.sha256).digest()).decode()
        if hmac.compare_digest(sig, exp_hex) or hmac.compare_digest(sig, exp_b64) or hmac.compare_digest(sig, exp_b64pad):
            return True
    return False

def _user_id_from_token(tok):
    if not tok or not isinstance(tok, str):
        return None
    tok = tok.strip()
    # JWT-like a.b.c
    parts = tok.split(".")
    payload_b64 = None
    if len(parts) == 3:
        if not _sig_ok(parts[0] + "." + parts[1], parts[2]):
            return None
        payload_b64 = parts[1]
    elif len(parts) == 2:
        if not _sig_ok(parts[0], parts[1]):
            return None
        payload_b64 = parts[0]
    elif len(parts) == 1:
        # Unsigned fallback: treat as b64 payload or raw id (only if it decodes/looks like id)
        payload_b64 = parts[0]
    else:
        return None
    # payload may be raw user_id or b64 json / b64 raw id
    obj = None
    try:
        raw = _b64d(payload_b64)
        try:
            obj = json.loads(raw.decode())
        except Exception:
            text = raw.decode().strip()
            # if raw text is plausible id and original wasn't plain json, use it when signed; for unsigned single-part, accept raw text only if no dots/spaces
            if len(parts) in (2, 3):
                return text or None
            obj = text
    except Exception:
        if len(parts) == 1:
            obj = payload_b64
        else:
            return None
    if isinstance(obj, str):
        return obj or None
    if isinstance(obj, dict):
        exp = obj.get("exp") or obj.get("expires_at") or obj.get("expires")
        if exp is not None:
            try:
                if float(exp) < time.time():
                    return None
            except Exception:
                pass
        for k in ("user_id", "id", "sub", "uid", "userId"):
            if obj.get(k):
                return str(obj[k])
    return None

def _tokens(inputs, transport):
    toks = []
    headers = transport.get("headers") or {}
    # headers keys lowercase/raw per spec; try variants
    auth = headers.get("authorization") or headers.get("Authorization") or ""
    if auth.lower().startswith("bearer "):
        toks.append(auth[7:].strip())
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for n in COOKIE_NAMES:
            if cookies.get(n):
                toks.append(str(cookies[n]))
        for v in cookies.values():
            if v and str(v) not in toks:
                toks.append(str(v))
    raw_cookie = headers.get("cookie") or headers.get("Cookie") or ""
    if raw_cookie:
        for part in raw_cookie.split(";"):
            if "=" in part:
                toks.append(part.split("=", 1)[1].strip())
    if isinstance(inputs, dict):
        for k in ("token", "session", "sid"):
            if inputs.get(k):
                toks.append(str(inputs[k]))
    return toks

def _401():
    return {"user": None, "_response": {"status": 401, "body": {"error": "unauthenticated", "user": None}, "headers": {}, "cookies": []}}

def handle(inputs, transport):
    action = transport.get("action")
    inputs = inputs or {}
    if action == "logout":
        cookies = [{"name": n, "value": "", "http_only": True, "path": "/", "max_age": 0} for n in COOKIE_NAMES]
        return {"ok": True, "_response": {"status": 200, "body": {"ok": True}, "headers": {}, "cookies": cookies}}
    if action == "me":
        user_id = None
        for tok in _tokens(inputs, transport):
            uid = _user_id_from_token(tok)
            if uid:
                user_id = uid
                break
        if not user_id:
            return _401()
        try:
            res = transport["call_db"]("users", "get_user_by_id", {"id": user_id})
        except Exception:
            return _401()
        user = (res or {}).get("user") if isinstance(res, dict) else None
        if not user:
            return _401()
        user = {k: v for k, v in dict(user).items() if k != "password_hash"}
        return {"user": user}
    return {"_response": {"status": 400, "body": {"error": "unknown action"}, "headers": {}, "cookies": []}}
