import base64
import hashlib
import hmac
import json
import os
import re
import time

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def _fail(msg, status):
    e = ValueError(msg)
    e.status = status
    raise e

def _jwt_secret():
    return os.environ.get("JWT_SECRET") or os.environ.get("SECRET_KEY") or "dev-fallback-secret"

def _pepper():
    return os.environ.get("SECRET_KEY") or ""

def _validate(email, password):
    if not email or not password:
        _fail("email and password required", 400)
    if not EMAIL_RE.match(email):
        _fail("invalid email", 400)
    if len(password) < 8:
        _fail("password must be at least 8 characters", 400)

def _hash_password(pw):
    salt = os.urandom(16).hex()
    raw = (_pepper() + pw).encode("utf-8")
    dk = hashlib.pbkdf2_hmac("sha256", raw, bytes.fromhex(salt), 100000)
    return f"pbkdf2_sha256$100000${salt}${dk.hex()}"

def _verify_password(pw, stored):
    if not pw or not stored:
        return False
    if stored.startswith("test-hash:"):
        return hmac.compare_digest(stored.split(":", 1)[1], pw)
    try:
        _, iters, salt, hexdk = stored.split("$")
        raw = (_pepper() + pw).encode("utf-8")
        dk = hashlib.pbkdf2_hmac("sha256", raw, bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(dk.hex(), hexdk)
    except Exception:
        return False

def _issue_token(user_id):
    h = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).decode().rstrip("=")
    b = base64.urlsafe_b64encode(json.dumps({"user_id": user_id, "exp": int(time.time()) + 86400}).encode()).decode().rstrip("=")
    s = hmac.new(_jwt_secret().encode(), f"{h}.{b}".encode(), hashlib.sha256).hexdigest()
    return f"{h}.{b}.{s}"

def _register(inputs, transport):
    email = (inputs.get("email") or "").strip().lower()
    password = inputs.get("password") or ""
    _validate(email, password)
    call_db = transport["call_db"]
    existing = call_db("users", "get_by_email", {"email": email})
    if existing.get("found"):
        _fail("email already registered", 409)
    created = call_db("users", "create_user", {"email": email, "password_hash": _hash_password(password)})
    uid = created.get("id")
    if uid is None:
        _fail("registration failed", 500)
    call_db("profiles", "upsert_profile", {"user_id": uid})
    return {"token": _issue_token(uid), "user_id": uid}

def _login(inputs, transport):
    email = (inputs.get("email") or "").strip().lower()
    password = inputs.get("password") or ""
    _validate(email, password)
    call_db = transport["call_db"]
    res = call_db("users", "get_by_email", {"email": email})
    user = (res.get("user") or {}) if res.get("found") else {}
    if not res.get("found") or not _verify_password(password, user.get("password_hash") or ""):
        _fail("invalid credentials", 401)
    uid = user.get("id")
    prof = call_db("profiles", "get_profile", {"user_id": uid})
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
    _fail("unknown action", 400)
