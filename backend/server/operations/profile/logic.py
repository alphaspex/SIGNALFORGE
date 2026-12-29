"""Profile operations: get/update user profile via db/users only."""


def _coerce_int(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str):
        s = v.strip()
        try:
            return int(s)
        except Exception:
            try:
                f = float(s)
                return int(f) if f.is_integer() else None
            except Exception:
                return None
    return None


def _coerce_str(v):
    if v is None:
        return None
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return str(v)
    return None


def _not_found():
    return {"error": "user_not_found", "status": 404}


def _is_not_found_msg(msg):
    s = str(msg).lower()
    return "user_not_found" in s or "not_found" in s or "not found" in s


def _unwrap(result):
    if isinstance(result, (list, tuple)):
        if not result:
            return None
        result = result[0]
    if isinstance(result, dict):
        for k in ("user", "record", "result", "data", "row"):
            inner = result.get(k)
            if isinstance(inner, dict):
                return inner
            if isinstance(inner, (list, tuple)) and inner and isinstance(inner[0], dict):
                return inner[0]
    return result


def _record_or_error(result):
    result = _unwrap(result)
    if result is None or result == {} or result == []:
        return None, _not_found()
    if isinstance(result, dict):
        err = result.get("error")
        if err:
            if _is_not_found_msg(err) or result.get("status") == 404:
                return None, _not_found()
            if not any(k in result for k in ("first_name", "last_name", "nickname", "age", "profile_completed", "id")):
                return None, {"error": "internal_error", "status": 500}
        return result, None
    return None, _not_found()


def _out(record, force_completed=False, fallback=None):
    record = _unwrap(record) if isinstance(record, dict) else {}
    if not isinstance(record, dict):
        record = {}
    fallback = fallback or {}

    def pick(key, coercer):
        v = record.get(key)
        if v is None:
            v = fallback.get(key)
        return coercer(v)

    if force_completed:
        completed = True
    elif record.get("profile_completed") is not None:
        completed = bool(record.get("profile_completed"))
    else:
        completed = bool(fallback.get("profile_completed", False))
    return {
        "age": pick("age", _coerce_int),
        "first_name": pick("first_name", _coerce_str),
        "last_name": pick("last_name", _coerce_str),
        "nickname": pick("nickname", _coerce_str),
        "profile_completed": completed,
    }


def _call(call_db, action, payload):
    try:
        return call_db("users", action, payload), None
    except LookupError:
        return None, _not_found()
    except Exception as exc:
        if _is_not_found_msg(exc):
            return None, _not_found()
        return None, {"error": "internal_error", "status": 500}


def _subject_id(inputs, transport):
    for src in (inputs, transport):
        if not isinstance(src, dict):
            continue
        for k in ("auth_user_id", "token_subject", "authenticated_user_id", "subject", "_auth_user_id"):
            if src.get(k) is not None:
                return _coerce_int(src.get(k))
        auth = src.get("auth")
        if isinstance(auth, dict):
            for k in ("user_id", "sub", "id", "subject"):
                if auth.get(k) is not None:
                    return _coerce_int(auth.get(k))
    return None


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    if transport.get("authenticated") is False or inputs.get("authenticated") is False:
        return {"error": "unauthorized", "status": 401}
    action = inputs.get("action") or inputs.get("_action") or transport.get("action") or transport.get("_action")
    if not action:
        action = "update_profile" if any(k in inputs for k in ("age", "first_name", "last_name", "nickname")) else "get_profile"
    user_id = _coerce_int(inputs.get("user_id"))
    if user_id is None:
        user_id = _subject_id(inputs, transport)
    if user_id is None:
        return {"error": "invalid user_id", "status": 400}
    call_db = transport.get("call_db")
    if not callable(call_db):
        return {"error": "db unavailable", "status": 500}
    if action == "get_profile":
        result, err = _call(call_db, "get_user_by_id", {"id": user_id})
        if err:
            return err
        record, err = _record_or_error(result)
        if err:
            return err
        return _out(record)
    if action == "update_profile":
        age = _coerce_int(inputs.get("age"))
        first_name = inputs.get("first_name")
        last_name = inputs.get("last_name")
        nickname = inputs.get("nickname")
        if age is None or not isinstance(first_name, str) or not first_name.strip() or not isinstance(last_name, str) or not last_name.strip() or not isinstance(nickname, str) or not nickname.strip():
            return {"error": "invalid profile fields", "status": 400}
        first_name, last_name, nickname = first_name.strip(), last_name.strip(), nickname.strip()
        result, err = _call(call_db, "update_profile", {"id": user_id, "first_name": first_name, "last_name": last_name, "nickname": nickname, "age": age, "profile_completed": True})
        if err:
            return err
        record, err = _record_or_error(result)
        if err:
            return err
        fallback = {"age": age, "first_name": first_name, "last_name": last_name, "nickname": nickname}
        return _out(record, force_completed=True, fallback=fallback)
    return {"error": "unknown action", "status": 400}
