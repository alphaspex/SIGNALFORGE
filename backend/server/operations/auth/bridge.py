feeds = "operations/auth"

OUTBOUND_BRIDGES = ["db/users", "db/user_profiles"]

ALLOWED_CALLERS = []


def validate_auth_inputs(inputs, transport):
    """Validate flat {email, password} inputs for register/login.

    HTTP body and bridge payloads are FLAT input dicts only.
    Extract email/password at top level; never expect a nested
    'inputs' envelope and never wrap in {inputs, outputs}.
    Returns (True, "") on success or (False, "invalid_input")
    which maps to HTTP 400 on invalid input.
    """
    if not isinstance(inputs, dict):
        return False, "invalid_input"
    email = inputs.get("email")
    password = inputs.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return False, "invalid_input"
    normalized_email = email.strip().lower()
    if "@" not in normalized_email or "." not in normalized_email:
        return False, "invalid_input"
    if len(password) < 6:
        return False, "invalid_input"
    inputs["email"] = normalized_email
    return True, ""


def normalize_flat_inputs(inputs, transport):
    """Normalize a flat payload to {'email': email, 'password': password}.

    Accepts the flat JSON body dict directly (request.json / body dict).
    Forwards only the flat dict to logic.handle via transport call.
    """
    if not isinstance(inputs, dict):
        return False, "invalid_input"
    email = inputs.get("email")
    password = inputs.get("password")
    if not isinstance(email, str) or not isinstance(password, str):
        return False, "invalid_input"
    inputs["email"] = email.strip().lower()
    return True, ""


ROUTES = [
    {
        "route_id": "auth_register",
        "method": "POST",
        "path": "/api/auth/register",
        "action": "register",
        "auth": "public",
        "inputs": {"email": "string", "password": "string"},
        "rate_limit": "20/min/IP",
    },
    {
        "route_id": "auth_login",
        "method": "POST",
        "path": "/api/auth/login",
        "action": "login",
        "auth": "public",
        "inputs": {"email": "string", "password": "string"},
        "rate_limit": "20/min/IP",
    },
]


RULES = [
    {
        "action": "register",
        "route_id": "auth_register",
        "fn": "validate_auth_inputs",
        "description": "trim+lowercase email; email contains '@' and '.'; password min 6 chars; 400 invalid_input on invalid input",
    },
    {
        "action": "login",
        "route_id": "auth_login",
        "fn": "validate_auth_inputs",
        "description": "trim+lowercase email; email contains '@' and '.'; password min 6 chars; 400 invalid_input on invalid input",
    },
    {
        "action": "register",
        "route_id": "auth_register",
        "fn": "normalize_flat_inputs",
        "description": "flat-dict forwarding: parse flat JSON body, forward {'email': email, 'password': password} to logic.handle; never wrap in {inputs, outputs} envelope",
    },
    {
        "action": "login",
        "route_id": "auth_login",
        "fn": "normalize_flat_inputs",
        "description": "flat-dict forwarding: parse flat JSON body, forward {'email': email, 'password': password} to logic.handle; never wrap in {inputs, outputs} envelope",
    },
    {
        "action": "register",
        "route_id": "auth_register",
        "rule": "duplicate_email_409",
        "description": "409 duplicate on register when email already exists",
    },
    {
        "action": "login",
        "route_id": "auth_login",
        "rule": "invalid_credentials_401",
        "description": "401 invalid_credentials on login for unknown email or wrong password",
    },
    {
        "action": "register",
        "route_id": "auth_register",
        "rule": "rate_limit_429",
        "description": "429 rate-limit register 20/min/IP",
    },
    {
        "action": "login",
        "route_id": "auth_login",
        "rule": "rate_limit_429",
        "description": "429 rate-limit login 20/min/IP",
    },
    {
        "action": "register",
        "route_id": "auth_register",
        "rule": "public_auth",
        "description": "public auth (no session required); response passthrough flat {user_id, email, profile_complete, next}",
    },
    {
        "action": "login",
        "route_id": "auth_login",
        "rule": "public_auth",
        "description": "public auth (no session required); response passthrough flat {user_id, email, profile_complete, next}",
    },
]
