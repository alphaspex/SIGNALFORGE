feeds = "db/users"

ROUTES = []

OUTBOUND_BRIDGES = []

ALLOWED_CALLERS = ["operations/auth"]


def _caller_from_transport(transport):
    if isinstance(transport, str):
        return transport
    if isinstance(transport, dict):
        for key in ("caller", "caller_service", "service", "source", "from"):
            value = transport.get(key)
            if isinstance(value, str) and value:
                return value
    return ""


def _normalize_email(value):
    if not isinstance(value, str):
        return ""
    return value.strip().lower()


def validate_caller(inputs, transport):
    caller = _caller_from_transport(transport)
    if caller not in ALLOWED_CALLERS:
        return (False, "caller not allowed: only operations/auth may call db/users")
    return (True, "")


def validate_password_hash_internal_only(inputs, transport):
    caller = _caller_from_transport(transport)
    if caller not in ALLOWED_CALLERS:
        return (False, "password_hash is internal only for operations/auth")
    return (True, "")


def validate_no_plaintext_password(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid_input")
    if "password" in inputs:
        return (False, "plaintext password not allowed; use password_hash")
    return (True, "")


def validate_create_user(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid_input")
    if inputs.get("action") != "create_user":
        return (True, "")
    email = _normalize_email(inputs.get("email"))
    if len(email) <= 3:
        return (False, "invalid_input: create_user requires a valid email")
    password_hash = inputs.get("password_hash")
    if not isinstance(password_hash, str) or not password_hash:
        return (False, "invalid_input: create_user requires password_hash")
    return (True, "")


def validate_get_user_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid_input")
    if inputs.get("action") != "get_user_by_email":
        return (True, "")
    if not _normalize_email(inputs.get("email")):
        return (False, "invalid_input: get_user_by_email requires email")
    return (True, "")


def validate_get_user_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid_input")
    if inputs.get("action") != "get_user_by_id":
        return (True, "")
    user_id = inputs.get("id")
    if not isinstance(user_id, str) or not user_id.strip():
        return (False, "invalid_input: get_user_by_id requires id")
    return (True, "")


def validate_email_normalization(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, "invalid_input")
    action = inputs.get("action")
    if action not in ("create_user", "get_user_by_email"):
        return (True, "")
    email = inputs.get("email")
    if not isinstance(email, str) or not _normalize_email(email):
        return (False, "invalid_input: email must be a non-empty string")
    return (True, "")


def validate(inputs, caller):
    if not isinstance(inputs, dict):
        return (False, "invalid_input")
    transport = caller if isinstance(caller, (dict, str)) else ""
    checks = (
        validate_caller,
        validate_password_hash_internal_only,
        validate_no_plaintext_password,
        validate_create_user,
        validate_get_user_by_email,
        validate_get_user_by_id,
        validate_email_normalization,
    )
    for check in checks:
        ok, error = check(inputs, transport)
        if not ok:
            return (False, error)
    return (True, "")


def forward(inputs, transport):
    if not isinstance(inputs, dict):
        return {"error": "invalid_input"}
    ok, error = validate(inputs, transport)
    if not ok:
        return {"error": "invalid_input"}
    forwarded = dict(inputs)
    forwarded.pop("password", None)
    if isinstance(forwarded.get("email"), str):
        forwarded["email"] = _normalize_email(forwarded["email"])
    if isinstance(forwarded.get("id"), str):
        forwarded["id"] = forwarded["id"].strip()
    return forwarded


RULES = [
    {"fn": "validate_caller"},
    {"fn": "validate_password_hash_internal_only"},
    {"fn": "validate_no_plaintext_password"},
    {"fn": "validate_create_user", "action": "create_user"},
    {"fn": "validate_get_user_by_email", "action": "get_user_by_email"},
    {"fn": "validate_get_user_by_id", "action": "get_user_by_id"},
    {"fn": "validate_email_normalization", "action": "create_user"},
    {"fn": "validate_email_normalization", "action": "get_user_by_email"},
]
