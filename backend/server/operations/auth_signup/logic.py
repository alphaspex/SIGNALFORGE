import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 260000)
    return f"pbkdf2_sha256$260000${salt.hex()}${dk.hex()}"


def _verify_password(password, stored):
    try:
        parts = str(stored or "").split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected = bytes.fromhex(parts[3])
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
        return hmac.compare_digest(dk, expected)
    except Exception:
        return False


def _safe_user(user):
    return {k: user.get(k) for k in ("id", "email", "display_name", "created_at") if k in user}


def _session_response(transport, user):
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
    safe_user = _safe_user(user)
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


def _lookup(transport, email):
    try:
        existing = transport["call_db"]("users", "get_user_by_email", {"email": email})
    except Exception:
        return None
    if existing and isinstance(existing, dict) and existing.get("id"):
        return existing
    return None


def _existing_result(transport, existing, password):
    if _verify_password(password, existing.get("password_hash")):
        return _session_response(transport, existing)
    return _err(409, "email already registered")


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

    existing = _lookup(transport, email)
    if existing:
        return _existing_result(transport, existing, password)

    try:
        user = transport["call_db"]("users", "create_user", {
            "email": email,
            "password_hash": _hash_password(password),
            "display_name": display_name,
        })
    except Exception as e:
        msg = str(e).lower()
        if "unique" in msg or "duplicate" in msg or "already exists" in msg:
            existing = _lookup(transport, email)
            if existing:
                return _existing_result(transport, existing, password)
            return _err(409, "email already registered")
        return _err(500, "could not create user")

    if not user or not user.get("id"):
        return _err(500, "could not create user")
    return _session_response(transport, user)
