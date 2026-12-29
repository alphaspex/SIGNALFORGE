import os
import re
import time
import hmac
import hashlib
import base64
import json

try:
    import bcrypt
except Exception:
    bcrypt = None

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _env(name, default=None):
    return os.environ.get(name, default)


def _hash_password(password: str, salt_rounds: int) -> str:
    if bcrypt is None:
        raise RuntimeError("bcrypt library is not available")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(salt_rounds)).decode("utf-8")


def _generate_session_token(user_id: str, secret: str) -> str:
    timestamp = str(int(time.time()))
    message = f"{user_id}:{timestamp}".encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).digest()
    token = base64.urlsafe_b64encode(signature + b":" + message).decode("utf-8")
    return token


def handle(inputs, transport):
    action = transport.get("action") or inputs.get("action")
    if action != "register":
        return {"success": False, "error": "invalid action"}

    email = inputs.get("email")
    password = inputs.get("password")

    if not email or not isinstance(email, str) or not EMAIL_RE.match(email):
        return {"success": False, "error": "valid email is required"}

    if not password or not isinstance(password, str) or len(password) < 8:
        return {"success": False, "error": "password must be at least 8 characters"}

    try:
        salt_rounds = int(_env("BCRYPT_SALT_ROUNDS", "12"))
    except Exception:
        salt_rounds = 12

    try:
        password_hash = _hash_password(password, salt_rounds)
    except Exception:
        return {"success": False, "error": "password hashing failed"}

    try:
        db_result = transport["call_db"]("db/users", "create_user", {
            "email": email,
            "password_hash": password_hash,
        })
    except Exception:
        return {"success": False, "error": "user creation failed"}

    if not db_result or not db_result.get("id"):
        return {"success": False, "error": "user creation failed"}

    user_id = str(db_result.get("id"))
    created_at = db_result.get("created_at")

    session_secret = _env("SESSION_SECRET")
    if not session_secret:
        return {"success": False, "error": "session configuration missing"}

    try:
        session_token = _generate_session_token(user_id, session_secret)
    except Exception:
        return {"success": False, "error": "session token generation failed"}

    return {
        "success": True,
        "user": {
            "id": user_id,
            "email": email,
            "profile_filled": False,
        },
        "session_token": session_token,
    }
