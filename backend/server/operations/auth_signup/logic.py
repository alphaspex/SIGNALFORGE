import os
import bcrypt
from datetime import datetime, timezone

def handle(inputs, transport):
    email = inputs.get("email")
    password = inputs.get("password")

    if not email or not password:
        return {"error": "email and password are required"}

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    result = transport["call_db"]("users", "auth_signup", {
        "email": email,
        "password": password_hash
    })

    return {
        "created_at": result.get("created_at") or datetime.now(timezone.utc).isoformat(),
        "email": result.get("email", email),
        "id": result.get("id")
    }
