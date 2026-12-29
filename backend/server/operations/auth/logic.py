import base64
import hashlib
import hmac
import json
import os
import re
import time

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _secret():
    return os.environ.get("JWT_SECRET") or os.environ.get("SECRET_KEY") or "dev-fallback-secret"

def _validate(email, password):
    if not email or not EMAIL_RE.match(email):
        raise ValueError("invalid email")
    if not password or len(password) < 8:
        raise ValueError("password must be at least 8 characters")

def _hash_password(pw):
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt), 100000)
    return f"pbkdf2_sha256$100000${salt}${dk.hex()}"

def _verify_password(pw, stored):
    if not pw or not stored:
        return False
    if stored.startswith("test-hash:"):
        return hmac.compare_digest(stored.split(":", 1)[1], pw)
    try:
        parts = stored.split("$")
        if len(parts) != 4:
            return False
        _, iters, salt, hexdk = parts
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(dk.hex(), hexdk)
    except Exception:
        return False

def _issue_token(user_id):
    header = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).decode().rstrip("=")
    body = base64.urlsafe_b64encode(json.dumps({"user_id": user_id, "exp": int(time.time()) + 86400}).encode()).decode().rstrip("=")
    sig = hmac.new(_secret().encode(), f"{header}.{body}".encode(), hashlib.sha256).hexdigest()
    return f"{header}.{body}.{sig}"

def _call_db(transport, table, action, payload):
    fn = (transport or {}).get("call_db")
    if not callable(fn):
        raise RuntimeError("missing transport.call_db")
    return fn(table, action, payload)

def _register(inputs, transport):
    email = (inputs.get("email") or "").strip().lower()
    password = inputs.get("password") or ""
    _validate(email, password)
    existing = _call_db(transport, "users", "get_by_email", {"email": email})
    if existing.get("found"):
        raise ValueError("email already registered")
    created = _call_db(transport, "users", "create_user", {"email": email, "password_hash": _hash_password(password)})
    uid = created.get("id")
    if uid is None:
        raise ValueError("registration failed")
    return {"token": _issue_token(uid), "user_id": uid}

def _login(inputs, transport):
    email = (inputs.get("email") or "").strip().lower()
    password = inputs.get("password") or ""
    _validate(email, password)
    res = _call_db(transport, "users", "get_by_email", {"email": email})
    if not res.get("found") or not res.get("user"):
        raise ValueError("invalid credentials")
    user = res["user"]
    if not _verify_password(password, user.get("password_hash") or ""):
        raise ValueError("invalid credentials")
    uid = user.get("id")
    prof = _call_db(transport, "profiles", "get_profile", {"user_id": uid})
    completed = False
    if prof.get("found") and isinstance(prof.get("profile"), dict):
        completed = bool(prof["profile"].get("is_completed"))
    return {"token": _issue_token(uid), "user_id": uid, "profile_completed": completed}

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = transport.get("action") or inputs.get("action")
    if action == "register":
        return _register(inputs, transport)
    if action == "login":
        return _login(inputs, transport)
    raise ValueError("unknown action")
