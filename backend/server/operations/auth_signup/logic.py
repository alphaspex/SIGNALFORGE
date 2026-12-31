import hashlib
import secrets
from datetime import datetime, timedelta, timezone


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260000)
    return f"pbkdf2_sha256$260000${salt.hex()}${dk.hex()}"


def handle(inputs, transport):
    inputs = inputs or {}
    email = str(inputs.get("email") or "").strip().lower()
    password = str(inputs.get("password") or "")
    display_name = inputs.get("display_name")
    if display_name is not None:
        display_name = str(display_name).strip() or None
    if not email or "@" not in email:
        return _err(400, "valid email is required")
    if not password:
        return _err(400, "password is required")

    # Duplicate check: get_user_by_email raises when not found in some bridges.
    try:
        existing = transport["call_db"]("users", "get_user_by_email", {"email": email})
    except Exception:
        existing = None
    if existing and isinstance(existing, dict) and existing.get("id"):
        return _err(409, "email already registered")

    try:
        user = transport["call_db"]("users", "create_user", {
            "email": email,
            "password_hash": _hash_password(password),
            "display_name": display_name,
        })
    except Exception as e:
        msg = str(e).lower()
        if "unique" in msg or "duplicate" in msg or "already exists" in msg:
            return _err(409, "email already registered")
        return _err(500, "could not create user")

    if not user or not user.get("id"):
        return _err(500, "could not create user")

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    try:
        transport["call_db"]("sessions", "create_session", {
            "user_id": str(user["id"]),
            "token_hash": token_hash,
            "expires_at": expires_at,
        })
    except Exception:
        return _err(500, "could not create session")

    safe_user = {k: v for k, v in user.items() if k != "password_hash"}
    return {
        "user": safe_user,
        "_response": {
            "status": 201,
            "body": {"user": safe_user},
            "headers": {},
            "cookies": [{
                "name": "session_token",
                "value": token,
                "http_only": True,
                "path": "/",
                "max_age": 7 * 24 * 3600,
                "same_site": "Lax",
            }],
        },
    }
