import base64
import hashlib
import hmac
import json
import os
import re
import time

import bcrypt

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _secret():
    s = os.environ.get("SESSION_SECRET")
    if s:
        return s.encode()
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        return hashlib.sha256(db_url.encode()).hexdigest().encode()
    return b"dev-only-change-me"


def _make_token(user):
    payload = {"user_id": str(user.get("id")), "email": user.get("email"), "exp": int(time.time()) + 7 * 24 * 3600}
    raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    sig = hmac.new(_secret(), raw.encode(), hashlib.sha256).hexdigest()
    return raw + "." + sig, payload["exp"]


def handle(inputs, transport):
    data = {}
    if isinstance(inputs, dict):
        data.update(inputs)
    if isinstance(transport, dict):
        for src in (transport.get("params"), transport.get("query"), transport.get("raw_body")):
            if isinstance(src, dict):
                for k, v in src.items():
                    data.setdefault(k, v)
    email = str(data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    display_name = data.get("display_name")
    if isinstance(display_name, str):
        display_name = display_name.strip() or None
    if not email or not EMAIL_RE.match(email):
        return _err(400, "valid email is required")
    if not isinstance(password, str) or len(password) < 8:
        return _err(400, "password must be at least 8 characters")
    call_db = transport["call_db"]
    try:
        existing = call_db("users", "get_user_by_email", {"email": email}) or {}
    except Exception as e:
        return _err(500, "could not check existing user: %s" % e)
    if existing.get("found"):
        return _err(409, "email already registered")
    try:
        user = call_db("users", "create_user", {
            "display_name": display_name,
            "email": email,
            "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode(),
        }) or {}
    except Exception as e:
        msg = str(e).lower()
        if "duplicate" in msg or "unique" in msg or "already" in msg:
            return _err(409, "email already registered")
        return _err(500, "could not create user: %s" % e)
    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    if not safe_user.get("email"):
        safe_user["email"] = email
    if display_name and not safe_user.get("display_name"):
        safe_user["display_name"] = display_name
    token, exp = _make_token(safe_user)
    user_id = str(safe_user.get("id"))
    safe_user["id"] = user_id
    session = {"token": token, "reg_token": token, "access_token": token, "user_id": user_id, "expires_at": exp}
    cookies = [
        {"name": "session", "value": token, "http_only": True, "path": "/", "max_age": 604800},
        {"name": "sid", "value": token, "http_only": True, "path": "/", "max_age": 604800},
    ]
    body = {"user": safe_user, "session": session, "token": token, "reg_token": token, "access_token": token, "user_id": user_id}
    return {"user": safe_user, "session": session, "token": token, "reg_token": token, "access_token": token, "user_id": user_id, "_response": {"status": 201, "body": body, "headers": {}, "cookies": cookies}}
