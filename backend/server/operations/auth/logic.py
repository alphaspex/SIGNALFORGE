import hashlib, hmac, os, json, base64

def _secret():
    return os.environ.get("SESSION_SECRET", "dev-secret-change-me").encode()

def _hash(pw):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 100000)
    return salt.hex() + "$" + h.hex()

def _verify(pw, stored):
    try:
        salt_hex, hash_hex = stored.split("$", 1)
        h = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), 100000)
        return hmac.compare_digest(h.hex(), hash_hex)
    except Exception:
        return False

def _token(user):
    payload = json.dumps({"id": str(user.get("id","")), "email": user.get("email","")}, separators=(",",":")).encode()
    b = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    sig = hmac.new(_secret(), b.encode(), hashlib.sha256).hexdigest()
    return b + "." + sig

def _clean(u):
    if not u: return {}
    return {k: u.get(k) for k in ("id","email","name","created_at") if k in u}

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _ok(user):
    token = _token(user)
    clean = _clean(user)
    return {"token": token, "user": clean, "_response": {"status": 200, "body": {"token": token, "user": clean}, "headers": {}, "cookies": [{"name": "sid", "value": token, "http_only": True, "path": "/"}]}}

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") if isinstance(transport, dict) else None
    email = str(inputs.get("email") or "").strip()
    password = str(inputs.get("password") or "")
    if action == "register":
        name = str(inputs.get("name") or "").strip()
        if not email or not name or not password.strip():
            return _err(400, "email, name and password are required")
        try:
            existing = transport["call_db"]("users", "get_user_by_email", {"email": email}).get("user")
        except Exception:
            existing = None
        if existing:
            return _err(409, "email already registered")
        try:
            res = transport["call_db"]("users", "create_user", {"email": email, "name": name, "password_hash": _hash(password)})
        except Exception as e:
            return _err(409, "email already registered") if "exist" in str(e).lower() or "duplicate" in str(e).lower() else _err(400, "could not create user")
        user = res.get("user") or {}
        if not user:
            return _err(400, "could not create user")
        return _ok(user)
    elif action == "login":
        if not email or not password:
            return _err(400, "email and password are required")
        try:
            user = transport["call_db"]("users", "get_user_by_email", {"email": email}).get("user")
        except Exception:
            user = None
        if not user or not _verify(password, str(user.get("password_hash") or "")):
            return _err(401, "invalid credentials")
        return _ok(user)
    return _err(400, "unknown action")
