import os
import uuid
from datetime import datetime, timedelta, timezone


def handle(inputs, transport):
    email = inputs.get("email")
    password = inputs.get("password")

    if not email or not isinstance(email, str):
        return {"error": "email is required"}, 400
    if not password or not isinstance(password, str):
        return {"error": "password is required"}, 400

    user = transport["call_db"]("users", "auth_login", {
        "email": email,
        "password": password,
    })

    if not user:
        return {"error": "invalid email or password"}, 401

    token = str(uuid.uuid4())
    token_hash = token
    expires_at = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()

    session = transport["call_db"]("sessions", "session_create", {
        "token_hash": token_hash,
        "user_id": str(user["id"]),
        "expires_at": expires_at,
    })

    transport["call_db"]("issue_activity", "log_activity", {
        "action": "login",
        "actor_id": int(user["id"]),
        "issue_id": 0,
        "new_values": {"email": email},
        "old_values": None,
    })

    return {
        "session": session,
        "user": user,
    }
