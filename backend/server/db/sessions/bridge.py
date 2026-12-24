"""Bridge for db/sessions - internal DB actions only, no public HTTP exposure."""
from datetime import datetime

ALLOWED_CALLERS = ["operations/auth", "operations/comments", "operations/projects", "operations/tasks", "operations/users"]

ROUTES = []

RULES = [
    {"action": "create_session", "fn": "validate_create_session"},
    {"action": "create_session", "field": "user_id", "type": "int>0"},
    {"action": "create_session", "field": "token_hash", "not_empty": True},
    {"action": "create_session", "field": "expires_at", "not_empty": True},
    {"action": "get_by_token_hash", "fn": "validate_get_by_token_hash"},
    {"action": "get_by_token_hash", "field": "token_hash", "not_empty": True},
    {"action": "delete_by_token_hash", "fn": "validate_delete_by_token_hash"},
    {"action": "delete_by_token_hash", "field": "token_hash", "not_empty": True},
    {"action": "delete_expired", "fn": "validate_delete_expired"},
    {"action": "delete_expired", "field": "now_iso", "not_empty": True},
    {"action": "delete_by_user", "fn": "validate_delete_by_user"},
    {"action": "delete_by_user", "field": "user_id", "type": "int>0"},
]


def _is_iso8601_utc(value):
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    if "T" not in text:
        return False
    if not (text.endswith("Z") or "+00:00" in text):
        return False
    try:
        datetime.fromisoformat(text.replace("Z", "+00:00"))
        return True
    except Exception:
        return False


def _unwrap(inputs):
    if not isinstance(inputs, dict):
        return inputs
    result = dict(inputs)
    for key in ("body", "data", "params", "request"):
        nested = inputs.get(key)
        if isinstance(nested, dict):
            result.update(nested)
    for key in ("action", "body", "data", "params", "request"):
        result.pop(key, None)
    return result


def _check_exact(inputs, allowed):
    data = _unwrap(inputs)
    if not isinstance(data, dict):
        return False, "inputs must be a dict"
    for raw in ("token", "raw_token", "rawToken", "access_token", "refresh_token"):
        if raw in data:
            return False, "raw token fields are rejected; token_hash only"
    keys = set(data.keys())
    if keys != set(allowed):
        return False, "fields must be exactly %s; got %s" % (sorted(allowed), sorted(keys))
    return True, ""


def _valid_user_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _valid_non_empty_str(value):
    return isinstance(value, str) and bool(value.strip())


def validate_create_session(inputs, transport):
    data = _unwrap(inputs)
    ok, err = _check_exact(data, {"user_id", "token_hash", "expires_at"})
    if not ok:
        return False, err
    if not _valid_user_id(data.get("user_id")):
        return False, "user_id must be int > 0"
    if not _valid_non_empty_str(data.get("token_hash")):
        return False, "token_hash must be non-empty str"
    if not _is_iso8601_utc(data.get("expires_at")):
        return False, "expires_at must be non-empty ISO8601 UTC str"
    return True, ""


def validate_get_by_token_hash(inputs, transport):
    data = _unwrap(inputs)
    ok, err = _check_exact(data, {"token_hash"})
    if not ok:
        return False, err
    if not _valid_non_empty_str(data.get("token_hash")):
        return False, "token_hash must be non-empty str"
    return True, ""


def validate_delete_by_token_hash(inputs, transport):
    data = _unwrap(inputs)
    ok, err = _check_exact(data, {"token_hash"})
    if not ok:
        return False, err
    if not _valid_non_empty_str(data.get("token_hash")):
        return False, "token_hash must be non-empty str"
    return True, ""


def validate_delete_expired(inputs, transport):
    data = _unwrap(inputs)
    ok, err = _check_exact(data, {"now_iso"})
    if not ok:
        return False, err
    if not _is_iso8601_utc(data.get("now_iso")):
        return False, "now_iso must be non-empty ISO8601 UTC str"
    return True, ""


def validate_delete_by_user(inputs, transport):
    data = _unwrap(inputs)
    ok, err = _check_exact(data, {"user_id"})
    if not ok:
        return False, err
    if not _valid_user_id(data.get("user_id")):
        return False, "user_id must be int > 0"
    return True, ""
