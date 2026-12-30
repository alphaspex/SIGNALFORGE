import os, hashlib, hmac, base64, secrets, time, json

def _secret():
    return (os.environ.get("SESSION_SECRET") or "dev-secret-change-me").encode()

def _hash(pw):
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200000).hex()
    return f"{salt}${h}"

def _check(pw, stored):
    try:
        salt, h = str(stored).split("$", 1)
        calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200000).hex()
        return hmac.compare_digest(calc, h)
    except Exception:
        return False

def _token(uid):
    exp = int(time.time()) + 7 * 86400
    payload = base64.urlsafe_b64encode(json.dumps({"user_id": uid, "exp": exp}).encode()).decode().rstrip("=")
    sig = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"

def _verify_token(tok):
    try:
        payload, sig = str(tok).rsplit(".", 1)
        expected = hmac.new(_secret(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        if int(data.get("exp", 0)) < int(time.time()):
            return None
        return int(data["user_id"])
    except Exception:
        return None

def _from_cookie_str(s):
    if not s:
        return None
    s = str(s)
    for part in s.split(";"):
        part = part.strip()
        if part.startswith("session="):
            return part[len("session="):].strip()
    return s if "." in s else None

def _extract(inputs, transport):
    inputs = inputs or {}
    for k in ("token", "session_cookie", "cookie"):
        if inputs.get(k):
            v = _from_cookie_str(inputs[k]) if k != "token" else inputs[k]
            if v:
                return v
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict) and cookies.get("session"):
        return cookies["session"]
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        if low.get("authorization"):
            a = str(low["authorization"])
            return a[7:].strip() if a.lower().startswith("bearer ") else a
        if low.get("cookie"):
            return _from_cookie_str(low["cookie"])
    return None

def _sanitize(u):
    if not u:
        return None
    return {k: u[k] for k in ("id", "email", "display_name", "created_at") if k in u}

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _with_cookie(body, token):
    return {**body, "_response": {"status": 200, "body": body, "headers": {}, "cookies": [{"name": "session", "value": token, "http_only": True, "path": "/", "same_site": "Lax"}]}}

def _session_user(inputs, transport):
    uid = _verify_token(_extract(inputs, transport) or "")
    if not uid:
        return None, None
    try:
        user = transport["call_db"]("users", "get_user_by_id", {"id": uid})
    except Exception:
        return uid, None
    return uid, _sanitize(user) if user else None

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") or inputs.get("action") or ""
    call_db = transport["call_db"]
    if action == "verify_session":
        uid, user = _session_user(inputs, transport)
        if not uid:
            return {"valid": False, "user": None, "user_id": None}
        return {"valid": True, "user": user, "user_id": uid}
    if action == "signup":
        email = str(inputs.get("email") or "").strip().lower()
        password = str(inputs.get("password") or "")
        if "@" not in email or not password:
            return _err(400, "Valid email and password required")
        try:
            existing = call_db("users", "get_user_by_email", {"email": email})
            if existing and existing.get("id"):
                return _err(409, "Email already registered")
        except Exception:
            pass
        try:
            user = call_db("users", "create_user", {"display_name": inputs.get("display_name") or email.split("@")[0], "email": email, "password_hash": _hash(password)})
        except Exception as e:
            return _err(400, str(e) or "Signup failed")
        token = _token(user["id"])
        return _with_cookie({"token": token, "user": _sanitize(user)}, token)
    if action == "login":
        email = str(inputs.get("email") or "").strip().lower()
        password = str(inputs.get("password") or "")
        if not email or not password:
            return _err(401, "Invalid email or password")
        try:
            user = call_db("users", "get_user_by_email", {"email": email})
        except Exception:
            return _err(401, "Invalid email or password")
        if not user or not _check(password, user.get("password_hash", "")):
            return _err(401, "Invalid email or password")
        token = _token(user["id"])
        return _with_cookie({"user": _sanitize(user)}, token)
    if action == "me":
        uid, user = _session_user(inputs, transport)
        if not uid or not user:
            return _err(401, "Unauthorized")
        return {"user": user}
    if action == "logout":
        body = {"ok": True}
        return {**body, "_response": {"status": 200, "body": body, "headers": {}, "cookies": [{"name": "session", "value": "", "http_only": True, "path": "/", "same_site": "Lax", "max_age": 0}]}}
    return _err(400, f"Unknown action: {action}")
