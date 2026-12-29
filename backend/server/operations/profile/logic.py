"""Profile operations: get/update user profile via db/users only."""


class ApiError(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.error = message
        self.status = status
        self.status_code = status


def _int(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str):
        try:
            return int(v.strip())
        except Exception:
            return None
    return None


def _str(v):
    if v is None:
        return None
    return v if isinstance(v, str) else str(v)


def _unwrap(result):
    if isinstance(result, (list, tuple)):
        result = result[0] if result else None
    if isinstance(result, dict):
        for k in ("user", "record", "result", "data", "row"):
            inner = result.get(k)
            if isinstance(inner, dict):
                return inner
            if isinstance(inner, (list, tuple)) and inner and isinstance(inner[0], dict):
                return inner[0]
    return result


def _record(result):
    result = _unwrap(result)
    if result is None or result == {} or result == []:
        raise ApiError("user_not_found", 404)
    if isinstance(result, dict) and result.get("error"):
        msg = str(result.get("error")).lower()
        if "not_found" in msg or "not found" in msg or result.get("status") == 404 or result.get("status_code") == 404:
            raise ApiError("user_not_found", 404)
        if not any(k in result for k in ("age", "first_name", "last_name", "nickname", "profile_completed", "id")):
            raise ApiError(str(result.get("error")), int(result.get("status") or result.get("status_code") or 500))
    if not isinstance(result, dict):
        raise ApiError("user_not_found", 404)
    return result


def _out(record, force_completed=False):
    completed = True if force_completed else bool(record.get("profile_completed", False))
    return {
        "age": _int(record.get("age")),
        "first_name": _str(record.get("first_name")),
        "last_name": _str(record.get("last_name")),
        "nickname": _str(record.get("nickname")),
        "profile_completed": bool(completed),
    }


def _call(transport, action, payload):
    call_db = transport.get("call_db")
    if not callable(call_db):
        raise ApiError("db unavailable", 500)
    try:
        return call_db("users", action, payload)
    except ApiError:
        raise
    except LookupError:
        raise ApiError("user_not_found", 404)
    except Exception as exc:
        msg = str(exc).lower()
        if "not_found" in msg or "not found" in msg or "user_not_found" in msg:
            raise ApiError("user_not_found", 404)
        status = getattr(exc, "status", None) or getattr(exc, "status_code", None)
        raise ApiError(str(exc) or "internal_error", int(status) if status else 500)


def _user_id(inputs, transport):
    uid = _int(inputs.get("user_id"))
    if uid is not None:
        return uid
    for src in (inputs, transport):
        if isinstance(src, dict):
            for k in ("auth_user_id", "token_subject", "authenticated_user_id", "subject"):
                if src.get(k) is not None:
                    return _int(src.get(k))
            auth = src.get("auth")
            if isinstance(auth, dict):
                for k in ("user_id", "sub", "id", "subject"):
                    if auth.get(k) is not None:
                        return _int(auth.get(k))
    return None


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or inputs.get("_action") or transport.get("action") or transport.get("_action")
    if not action:
        action = "update_profile" if any(k in inputs for k in ("age", "first_name", "last_name", "nickname")) else "get_profile"
    user_id = _user_id(inputs, transport)
    if user_id is None:
        raise ApiError("invalid user_id", 400)
    if action == "get_profile":
        record = _record(_call(transport, "get_user_by_id", {"id": user_id}))
        return _out(record)
    if action == "update_profile":
        age = _int(inputs.get("age"))
        first_name, last_name, nickname = inputs.get("first_name"), inputs.get("last_name"), inputs.get("nickname")
        if age is None or not isinstance(first_name, str) or not isinstance(last_name, str) or not isinstance(nickname, str):
            raise ApiError("invalid profile fields", 400)
        payload = {"id": user_id, "age": age, "first_name": first_name, "last_name": last_name, "nickname": nickname, "profile_completed": True}
        record = _record(_call(transport, "update_profile", payload))
        out = _out(record, force_completed=True)
        # Fill any missing fields from validated inputs, keep exactly 5 keys
        if out["age"] is None:
            out["age"] = age
        if out["first_name"] is None:
            out["first_name"] = first_name
        if out["last_name"] is None:
            out["last_name"] = last_name
        if out["nickname"] is None:
            out["nickname"] = nickname
        return out
    raise ApiError("unknown action", 400)
