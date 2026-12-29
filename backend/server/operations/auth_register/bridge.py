def validate_register_inputs(inputs, transport):
    email = inputs.get("email")
    password = inputs.get("password")
    if not email or not isinstance(email, str):
        return False, "email is required"
    if "@" not in email or "." not in email.split("@")[-1]:
        return False, "email must be a valid email address"
    if not password or not isinstance(password, str):
        return False, "password is required"
    if len(password) < 8:
        return False, "password must be at least 8 characters"
    return True, ""

def auth_none(inputs, transport):
    return True, ""

ROUTES = [
    {
        "route_id": "auth_register_post",
        "method": "POST",
        "path": "/api/auth/register",
        "action": "register",
        "auth": "none",
        "rules": [
            {"fn": "validate_register_inputs"},
            {"fn": "auth_none"}
        ]
    }
]

OUTBOUND_BRIDGES = ["db/users"]

ALLOWED_CALLERS = []

RULES = [
    {"action": "register", "validation": {"email": {"required": True, "format": "email"}, "password": {"required": True, "min_length": 8}}, "auth": "none"}
]
