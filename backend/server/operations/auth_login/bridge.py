import re

ROUTES = [
    {
        "route_id": "auth_login_post",
        "method": "POST",
        "path": "/api/auth/login",
        "action": "auth_login",
        "auth": "none",
        "rules": []
    }
]

OUTBOUND_BRIDGES = ["db/users"]

ALLOWED_CALLERS = []

RULES = [
    {
        "action": "auth_login",
        "fn": "validate_auth_login_inputs"
    }
]


def validate_auth_login_inputs(inputs, transport):
    email = inputs.get("email")
    password = inputs.get("password")
    if not isinstance(email, str) or not email.strip():
        return False, "email is required"
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
        return False, "email must be a valid email address"
    if not isinstance(password, str) or len(password) < 8:
        return False, "password must be at least 8 characters"
    return True, ""
