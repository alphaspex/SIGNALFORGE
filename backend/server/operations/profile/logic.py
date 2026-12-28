import base64
import hashlib
import hmac
import json
import os
import time

ROUTES = [
    {"route_id": "profile-me", "action": "me"},
    {"route_id": "profile-save", "action": "save"},
]
OUTBOUND_BRIDGES = [
    "db/profiles.profiles.get_by_user_id",
    "db/profiles.profiles.upsert_by_user_id",
    "db/users.users.get_by_id",
]
ALLOWED_CALLERS = ["frontend"]
RULES = {
    "ownership_enforced": True,
    "no_admin": True,
    "auth_required_both_routes": True,
}


def _b64url_decode(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    padding = b"=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _verify_token(token_str, secret=None):
    try:
        if not token_str or not isinstance(token_str, str):
            return None
        if secret is None:
            secret = os.environ.get("AUTH_SECRET", "")
        if not secret:
            return None
        parts = token_str.strip().split(".")
        if len(parts) != 2:
            return None
        payload_b64, signature = parts
        if not payload_b64 or not signature:
            return None
        secret_bytes = secret.encode("utf-8") if isinstance(secret, str) else secret
        expected_hex = hmac.new(secret_bytes, payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
        expected_b64 = base64.urlsafe_b64encode(hmac.new(secret_bytes, payload_b64.encode("utf-8"), hashlib.sha256).digest()).decode("utf-8").rstrip("=")
        sig = signature.strip()
        valid = hmac.compare_digest(sig, expected_hex) or hmac.compare_digest(sig, expected_b64)
        if not valid:
            # Also try raw digest base64 with padding comparison
            try:
                padded = sig + "=" * (-len(sig) % 4)
                if hmac.compare_digest(base64.urlsafe_b64decode(padded.encode("utf-8")), hmac.new(secret_bytes, payload_b64.encode("utf-8"), hashlib.sha256).digest()):
                    valid = True
            except Exception:
                pass
        if not valid:
            return None
        payload_raw = _b64url_decode(payload_b64)
        payload = json.loads(payload_raw.decode("utf-8"))
        if not isinstance(payload, dict):
            return None
        exp = payload.get("exp")
        if exp is not None:
            try:
                if float(exp) < time.time():
                    return None
            except Exception:
                return None
        user_id = payload.get("sub")
        if user_id is None:
            user_id = payload.get("user_id")
        if user_id is None:
            user_id = payload.get("id")
        if user_id is None or (isinstance(user_id, str) and not user_id.strip()):
            return None
        return user_id
    except Exception:
        return None


def _err(status, message):
    return {"status": status, "body": {"error": str(message)}}


def _call_db(transport, table, action, payload):
    call = None
    if isinstance(transport, dict):
        call = transport.get("call_db")
    if call is None:
        raise RuntimeError("transport call_db unavailable")
    return call(table, action, payload)


def _unwrap_row(result):
    if isinstance(result, dict):
        if "first_name" in result or "last_name" in result or "age" in result or "nickname" in result:
            return result
        for key in ("profile", "row", "data"):
            if isinstance(result.get(key), dict):
                return result.get(key)
    return result


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    try:
        secret = os.environ["AUTH_SECRET"]
    except Exception:
        return _err(401, "missing or invalid authorization")
    headers = inputs.get("headers") if isinstance(inputs.get("headers"), dict) else {}
    auth_header = headers.get("Authorization") or inputs.get("auth_header") or inputs.get("authorization")
    if not auth_header or not isinstance(auth_header, str) or not auth_header.startswith("Bearer "):
        return _err(401, "missing or invalid authorization")
    token_str = auth_header[7:].strip()
    if not token_str:
        return _err(401, "missing or invalid authorization")
    token_user_id = _verify_token(token_str, secret)
    if token_user_id is None:
        return _err(401, "missing or invalid authorization")
    try:
        user_row = _call_db(transport, "db/users", "users.get_by_id", {"id": token_user_id})
    except Exception as exc:
        return _err(401, str(exc) or "missing or invalid authorization")
    if not user_row:
        return _err(401, "missing or invalid authorization")
    action = inputs.get("action")
    if not action and isinstance(transport, dict):
        action = transport.get("action")
    if action == "me":
        try:
            result = _call_db(transport, "db/profiles", "profiles.get_by_user_id", {"user_id": token_user_id})
        except Exception as exc:
            return _err(400, str(exc) or "failed to load profile")
        if result is None:
            return {"status": 200, "body": {"profile": None, "profile_completed": False}}
        row = _unwrap_row(result)
        if not row:
            return {"status": 200, "body": {"profile": None, "profile_completed": False}}
        if not isinstance(row, dict):
            return {"status": 200, "body": {"profile": None, "profile_completed": False}}
        try:
            age_val = int(row.get("age")) if row.get("age") is not None else 0
        except Exception:
            try:
                age_val = int(float(str(row.get("age")).strip()))
            except Exception:
                age_val = 0
        profile = {
            "first_name": row.get("first_name"),
            "last_name": row.get("last_name"),
            "age": age_val,
            "nickname": row.get("nickname"),
        }
        def _nonempty(v):
            return isinstance(v, str) and bool(v.strip())
        completed = bool(_nonempty(profile["first_name"]) and _nonempty(profile["last_name"]) and _nonempty(profile["nickname"]) and age_val > 0)
        return {"status": 200, "body": {"profile": profile, "profile_completed": completed}}
    if action == "save":
        first_name = inputs.get("first_name")
        last_name = inputs.get("last_name")
        age_raw = inputs.get("age")
        nickname = inputs.get("nickname")
        if not isinstance(first_name, str) or not first_name.strip():
            return _err(400, "first_name is required")
        if not isinstance(last_name, str) or not last_name.strip():
            return _err(400, "last_name is required")
        if not isinstance(nickname, str) or not nickname.strip():
            return _err(400, "nickname is required")
        parsed_age = None
        if isinstance(age_raw, bool):
            return _err(400, "age must be a positive integer")
        if isinstance(age_raw, int):
            parsed_age = age_raw
        elif isinstance(age_raw, str):
            stripped = age_raw.strip()
            if not stripped:
                return _err(400, "age must be a positive integer")
            try:
                parsed_age = int(stripped)
            except Exception:
                return _err(400, "age must be a positive integer")
            if str(parsed_age) != stripped and not (stripped.lstrip("+-").isdigit()):
                return _err(400, "age must be a positive integer")
        else:
            return _err(400, "age must be a positive integer")
        if parsed_age is None or parsed_age <= 0:
            return _err(400, "age must be a positive integer")
        trimmed_first = first_name.strip()
        trimmed_last = last_name.strip()
        trimmed_nick = nickname.strip()
        try:
            _call_db(transport, "db/profiles", "profiles.upsert_by_user_id", {"user_id": token_user_id, "first_name": trimmed_first, "last_name": trimmed_last, "age": parsed_age, "nickname": trimmed_nick})
        except Exception as exc:
            return _err(400, str(exc) or "failed to save profile")
        profile = {"first_name": trimmed_first, "last_name": trimmed_last, "age": parsed_age, "nickname": trimmed_nick}
        return {"status": 200, "body": {"profile": profile, "profile_completed": True}}
    return _err(400, "unknown action")
