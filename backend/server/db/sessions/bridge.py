"""Bridge for db/sessions - internal DB actions only, no public HTTP exposure. Validators align to audited canonical transport['call_db'] shape from operations/framework: unwrap body/data/params/request/payload from inputs and transport, no exact-keys rejection."""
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


_CONTAINERS = ("body", "data", "params", "request", "payload")
_RAW_KEYS = ("token", "raw_token", "access_token", "refresh_token", "rawToken")


def _unwrap(inputs, transport=None):
    # Align to audited canonical transport['call_db'] shape from operations/framework:
    # unwrap containers body/data/params/request/payload from inputs AND transport
    # (including transport['call_db']), nested first, flat precedence, then drop
    # action/container/call_db/raw-token keys. Extra/container keys never reject.
    result = {}

    def _apply_nested(src):
        if not isinstance(src, dict):
            return
        inner = src.get("call_db")
        if isinstance(inner, dict):
            _apply_nested(inner)
        for key in _CONTAINERS:
            nested = src.get(key)
            if isinstance(nested, dict):
                _apply_nested(nested)
                for kk, vv in nested.items():
                    if kk in _CONTAINERS or kk == "action" or kk == "call_db" or kk in _RAW_KEYS:
                        continue
                    result[kk] = vv

    def _apply_flat(src):
        if not isinstance(src, dict):
            return
        inner = src.get("call_db")
        if isinstance(inner, dict):
            _apply_flat(inner)
        for kk, vv in src.items():
            if kk in _CONTAINERS or kk == "action" or kk == "call_db" or kk in _RAW_KEYS:
                continue
            result[kk] = vv

    _apply_nested(transport)
    _apply_nested(inputs)
    _apply_flat(transport)
    _apply_flat(inputs)
    return result


def _valid_user_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _valid_non_empty_str(value):
    return isinstance(value, str) and bool(value.strip())


def validate_create_session(inputs, transport):
    data = _unwrap(inputs, transport)
    if not _valid_user_id(data.get("user_id")):
        return False, "user_id must be int > 0"
    if not _valid_non_empty_str(data.get("token_hash")):
        return False, "token_hash must be non-empty str"
    if not _is_iso8601_utc(data.get("expires_at")):
        return False, "expires_at must be non-empty ISO8601 UTC str"
    return True, ""


def validate_get_by_token_hash(inputs, transport):
    data = _unwrap(inputs, transport)
    if not _valid_non_empty_str(data.get("token_hash")):
        return False, "token_hash must be non-empty str"
    return True, ""


def validate_delete_by_token_hash(inputs, transport):
    data = _unwrap(inputs, transport)
    if not _valid_non_empty_str(data.get("token_hash")):
        return False, "token_hash must be non-empty str"
    return True, ""


def validate_delete_expired(inputs, transport):
    data = _unwrap(inputs, transport)
    if not _is_iso8601_utc(data.get("now_iso")):
        return False, "now_iso must be non-empty ISO8601 UTC str"
    return True, ""


def validate_delete_by_user(inputs, transport):
    data = _unwrap(inputs, transport)
    if not _valid_user_id(data.get("user_id")):
        return False, "user_id must be int > 0"
    return True, ""
