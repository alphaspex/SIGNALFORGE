"""Operations bridge for auth (register/login).

Unified backend law: ROUTES, OUTBOUND_BRIDGES, ALLOWED_CALLERS and RULES
are declared here. handle() validates inputs and forwards to logic
handle/dispatch via the framework action mapping (no sibling imports).
Public routes: auth='none', no Bearer required to call them. On success
logic issues an HMAC Bearer token signed with AUTH_SECRET; the frontend
then sends 'Authorization: Bearer <token>' on protected routes. No
sessions or cookies are used. Least-privilege: only the outbound db
targets listed below may be called, and password_hash is never exposed.
"""

ROUTES = [
    {
        "route_id": "auth-register",
        "method": "POST",
        "path": "/api/auth/register",
        "action": "register",
        "auth": "none",
        "inputs": {
            "email": {"type": "string", "required": True},
            "password": {"type": "string", "required": True},
        },
        "rate_limit": "basic per-IP throttle if framework supports else validation only",
        "rules": [{"fn": "validate_auth_inputs"}],
    },
    {
        "route_id": "auth-login",
        "method": "POST",
        "path": "/api/auth/login",
        "action": "login",
        "auth": "none",
        "inputs": {
            "email": {"type": "string", "required": True},
            "password": {"type": "string", "required": True},
        },
        "rate_limit": "basic per-IP throttle if framework supports else validation only",
        "rules": [{"fn": "validate_auth_inputs"}],
    },
]

OUTBOUND_BRIDGES = [
    "db/users.users.create",
    "db/users.users.get_by_email",
    "db/users.users.get_by_id",
    "db/profiles.profiles.get_by_user_id",
]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {
        "action": "register",
        "route_id": "auth-register",
        "fn": "validate_auth_inputs",
        "description": "email must contain '@' and password must be non-empty else 400 {error:string}; duplicate email -> 409 {error:string}; never expose password_hash",
    },
    {
        "action": "login",
        "route_id": "auth-login",
        "fn": "validate_auth_inputs",
        "description": "email must contain '@' and password must be non-empty else 400 {error:string}; missing/invalid credentials -> 401 {error:string}; never expose password_hash",
    },
]


def validate_auth_inputs(inputs, transport):
    """Guard for register/login: (bool, str)."""
    if not isinstance(inputs, dict):
        return (False, "invalid request")
    email = inputs.get("email")
    password = inputs.get("password")
    if not isinstance(email, str) or "@" not in email or not email.strip():
        return (False, "valid email is required")
    if not isinstance(password, str) or not password:
        return (False, "password is required")
    return (True, "")


def strip_password_hash(value):
    """Recursively remove password_hash so it is never exposed."""
    if isinstance(value, dict):
        return {
            key: strip_password_hash(item)
            for key, item in value.items()
            if key != "password_hash"
        }
    if isinstance(value, list):
        return [strip_password_hash(item) for item in value]
    return value


def handle(inputs, transport):
    """Validate and forward to logic handle/dispatch for the action.

    Field mappings applied by logic per contract: email->email,
    password_hash->password_hash, user_id->id. This bridge only
    validates, scopes to register/login, and returns the forward
    descriptor; the framework dispatches to logic.handle/dispatch.
    """
    if not isinstance(inputs, dict):
        return {"statusCode": 400, "body": {"error": "invalid request"}}
    action = inputs.get("action")
    if not action and isinstance(transport, dict):
        action = transport.get("action")
    if action not in ("register", "login"):
        return {"statusCode": 400, "body": {"error": "invalid action"}}
    ok, error = validate_auth_inputs(inputs, transport)
    if not ok:
        return {"statusCode": 400, "body": {"error": error}}
    forwarded = {
        "email": inputs.get("email"),
        "password": inputs.get("password"),
    }
    return {
        "statusCode": 200,
        "body": {},
        "action": action,
        "inputs": forwarded,
        "forward": {
            "target": "logic",
            "action": action,
            "inputs": forwarded,
        },
    }
