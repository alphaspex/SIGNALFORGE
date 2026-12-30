import os, re, hashlib, hmac, time

def _secret():
    return (os.environ.get("SESSION_SECRET") or "dev-secret-change-me-stable-fallback").encode()

def _hash(pw):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 200000)
    return f"pbkdf2_sha256$200000${salt.hex()}${h.hex()}"

def _check(pw, stored):
    try:
        s = str(stored or "")
        if s.startswith("pbkdf2_sha256$"):
            _, it, salt_hex, hash_hex = s.split("$", 3)
            calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), int(it)).hex()
            return hmac.compare_digest(calc, hash_hex)
        if "$" in s:  # legacy salt$hash from prior rows
            salt, h = s.split("$", 1)
            calc = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200000).hex()
            return hmac.compare_digest(calc, h)
        return hmac.compare_digest(str(pw), s) if s else False
    except Exception:
        return False

def _token(uid):
    issued = int(time.time())
    msg = f"{uid}.{issued}"
    sig = hmac.new(_secret(), msg.encode(), hashlib.sha256).hexdigest()
    return f"{msg}.{sig}"

def _verify_token(tok):
    try:
        uid_s, issued_s, sig = str(tok).strip().split(".", 2)
        expected = hmac.new(_secret(), f"{uid_s}.{issued_s}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        issued = int(issued_s)
        now = int(time.time())
        if issued > now + 60 or now - issued > 30 * 86400:
            return None
        return int(uid_s)
    except Exception:
        return None

def _from_cookie_str(s):
    if not s:
        return None
    s = str(s).strip()
    if s.lower().startswith("bearer "):
        return s[7:].strip()
    for part in s.split(";"):
        part = part.strip()
        if part.startswith("session="):
            return part[len("session="):].strip()
    return s if "." in s else None

def _extract(inputs, transport):
    inputs = inputs or {}
    for k in ("token", "session_cookie", "cookie"):
        if inputs.get(k):
            v = _from_cookie_str(inputs[k])
            if v:
                return v
    cookies = (transport or {}).get("cookies") or {}
    if isinstance(cookies, dict) and cookies.get("session"):
        return _from_cookie_str(cookies["session"])
    headers = (transport or {}).get("headers") or {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        if low.get("authorization"):
            return _from_cookie_str(low["authorization"])
        if low.get("cookie"):
            return _from_cookie_str(low["cookie"])
    return None

def _sanitize(u):
    if not u or not isinstance(u, dict):
        return None
    return {k: u[k] for k in ("id", "email", "display_name", "created_at") if k in u}

def _err(status, error, message):
    body = {"error": error, "message": message, "status": status, "status_code": status}
    return {**body, "_response": {"status": status, "body": body, "headers": {}, "cookies": []}}

def _ok(body, status=200, token=None, clear=False):
    cookie_val = "" if clear else (token or "")
    set_cookie = "session=; HttpOnly; Path=/; Max-Age=0" if clear else f"session={token}; HttpOnly; Path=/; SameSite=Lax"
    out = {**body, "set_cookie": set_cookie, "headers": {"Set-Cookie": set_cookie}}
    out["_response"] = {"status": status, "body": body, "headers": {"Set-Cookie": set_cookie},
        "cookies": [{"name": "session", "value": cookie_val, "http_only": True, "path": "/", "same_site": "Lax", **({"max_age": 0} if clear else {})}]}
    return out

def _session_user(inputs, transport):
    try:
        uid = _verify_token(_extract(inputs, transport) or "")
        if not uid:
            return None, None
        user = transport["call_db"]("users", "get_user_by_id", {"id": uid})
        if not user or (isinstance(user, dict) and user.get("error")):
            return None, None
        safe = _sanitize(user)
        return (uid, safe) if safe else (None, None)
    except Exception:
        return None, None

def _db_error_result(res):
    if isinstance(res, dict) and res.get("error"):
        err = str(res["error"]); msg = str(res.get("message") or err)
        status = 409 if err == "duplicate_email" else 400 if err == "validation_error" else int(res.get("status") or res.get("status_code") or 500)
        if err == "duplicate_email":
            msg = "An account with this email already exists"
        return _err(status, err, msg)
    return None

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") or inputs.get("action") or ""
    call_db = transport["call_db"]
    if action == "verify_session":
        uid, user = _session_user(inputs, transport)
        return {"valid": True, "user_id": uid, "user": user} if uid and user else {"valid": False}
    if action == "signup":
        email = str(inputs.get("email") or "").strip().lower()
        password = inputs.get("password")
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
            return _err(400, "validation_error", "valid email is required")
        if not isinstance(password, str) or not password:
            return _err(400, "validation_error", "password is required")
        display_name = str(inputs.get("display_name") or "").strip() or None
        try:
            existing = call_db("users", "get_user_by_email", {"email": email})
        except Exception as e:
            return _err(500, "database_error", str(e) or "database error")
        mapped = _db_error_result(existing)
        if mapped:
            return mapped
        if isinstance(existing, dict) and existing.get("id"):
            return _err(409, "duplicate_email", "An account with this email already exists")
        try:
            user = call_db("users", "create_user", {"email": email, "password_hash": _hash(password), "display_name": display_name})
        except Exception as e:
            return _err(500, "database_error", str(e) or "database error")
        mapped = _db_error_result(user)
        if mapped:
            return mapped
        if not isinstance(user, dict) or not user.get("id"):
            return _err(500, "database_error", "database error")
        token = _token(user["id"])
        return _ok({"user": _sanitize(user), "token": token}, status=201, token=token)
    if action == "login":
        email = str(inputs.get("email") or "").strip().lower()
        password = inputs.get("password")
        if not email:
            return _err(400, "validation_error", "valid email is required")
        if not isinstance(password, str) or not password:
            return _err(400, "validation_error", "password is required")
        try:
            user = call_db("users", "get_user_by_email", {"email": email})
        except Exception as e:
            return _err(500, "database_error", str(e) or "database error")
        mapped = _db_error_result(user)
        if mapped and user.get("error") not in ("not_found",):
            return mapped
        if not user or not isinstance(user, dict) or not user.get("id") or not _check(password, user.get("password_hash", "")):
            return _err(401, "invalid_credentials", "Invalid email or password")
        token = _token(user["id"])
        return _ok({"user": _sanitize(user), "token": token}, token=token)
    if action == "me":
        uid, user = _session_user(inputs, transport)
        if not uid or not user:
            return _err(401, "unauthorized", "Authentication required")
        return {"user": user}
    if action == "logout":
        return _ok({"ok": True}, clear=True)
    return _err(400, "validation_error", f"Unknown action: {action}")
