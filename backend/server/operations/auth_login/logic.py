import base64, hashlib, hmac, json, os, time

def _b64(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def _unb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

def _secret():
    return (os.environ.get("SESSION_SECRET") or os.environ.get("AUTH_SECRET") or os.environ.get("JWT_SECRET") or "dev-session-secret-change-me").encode()

def _verify(password, stored):
    if not stored or not isinstance(stored, str):
        return False
    pw = password.encode()
    try:
        if stored.startswith("$2a$") or stored.startswith("$2b$") or stored.startswith("$2y$"):
            try:
                import bcrypt
                return bool(bcrypt.checkpw(pw, stored.encode()))
            except Exception:
                return False
        if stored.startswith("pbkdf2_sha256$"):
            _, iters, salt, expected = stored.split("$", 3)
            iters = int(iters)
            dk = hashlib.pbkdf2_hmac("sha256", pw, salt.encode(), iters)
            # expected may be b64 or hex
            try:
                exp = _unb64(expected)
            except Exception:
                exp = bytes.fromhex(expected)
            if hmac.compare_digest(dk, exp):
                return True
            try:
                return hmac.compare_digest(dk.hex(), expected)
            except Exception:
                return False
        if stored.startswith("pbkdf2$") or "$" in stored and stored.count("$") >= 2:
            parts = stored.split("$")
            # salt$hash (sha256 hex) fallback
            if len(parts) == 2:
                calc = hashlib.sha256(parts[0].encode() + pw).hexdigest()
                return hmac.compare_digest(calc, parts[1])
        if len(stored) == 64 and all(c in "0123456789abcdefABCDEF" for c in stored):
            return hmac.compare_digest(hashlib.sha256(pw).hexdigest(), stored.lower())
        # plain fallback (constant-time)
        return hmac.compare_digest(password, stored)
    except Exception:
        return False

def _dummy():
    hashlib.pbkdf2_hmac("sha256", b"dummy-password", b"dummy-salt", 100000)

def _token(user):
    payload = {"sub": str(user.get("id") or ""), "email": user.get("email") or "", "exp": int(time.time()) + 7*24*3600}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
    return body + "." + sig

def _err():
    return {"_response": {"status": 401, "body": {"error": "Invalid credentials"}, "headers": {}, "cookies": []}, "session_cookie": None, "user": {}}

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") if isinstance(transport, dict) else None
    if action == "get_user_by_email":
        email = inputs.get("email") or ""
        res = transport["call_db"]("users", "get_user_by_email", {"email": email})
        return {"found": bool(res.get("found")), "id": res.get("id"), "email": res.get("email"), "display_name": res.get("display_name"), "created_at": res.get("created_at"), "password_hash": res.get("password_hash")}
    # login (default)
    email = (inputs.get("email") or "").strip()
    password = inputs.get("password") or ""
    if not email or not password:
        _dummy()
        return _err()
    try:
        res = transport["call_db"]("users", "get_user_by_email", {"email": email})
    except Exception:
        _dummy()
        return _err()
    if not res or not res.get("found"):
        _dummy()
        return _err()
    if not _verify(password, res.get("password_hash") or ""):
        return _err()
    user = {"id": res.get("id"), "email": res.get("email"), "display_name": res.get("display_name"), "created_at": res.get("created_at")}
    token = _token(user)
    cookies = [
        {"name": "session", "value": token, "http_only": True, "path": "/"},
        {"name": "sid", "value": token, "http_only": True, "path": "/"},
    ]
    return {"_response": {"status": 200, "body": {"session_cookie": token, "user": user}, "headers": {}, "cookies": cookies}, "session_cookie": token, "user": user}
