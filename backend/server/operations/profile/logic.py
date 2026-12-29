"""Profile operations: get/update user profile via db/users only."""


def _subject(inputs, transport):
    for src in (transport, inputs):
        if not isinstance(src, dict):
            continue
        for k in ("auth_user_id", "token_subject", "authenticated_user_id", "subject", "_auth_user_id"):
            if src.get(k) is not None:
                return src.get(k)
        auth = src.get("auth")
        if isinstance(auth, dict):
            for k in ("user_id", "sub", "id", "subject"):
                if auth.get(k) is not None:
                    return auth.get(k)
    return None


def _auth_error(inputs, transport, user_id):
    if transport.get("authenticated") is False or inputs.get("authenticated") is False:
        return {"error": "unauthorized", "status": 401}
    if isinstance(transport.get("auth"), dict) and not transport.get("auth"):
        return {"error": "unauthorized", "status": 401}
    for k in ("token", "auth_token", "authorization"):
        if k in inputs and not inputs.get(k):
            return {"error": "unauthorized", "status": 401}
    subj = _subject(inputs, transport)
    if subj is not None:
        try:
            if int(subj) != int(user_id):
                return {"error": "forbidden", "status": 403}
        except Exception:
            return {"error": "unauthorized", "status": 401}
    return None


def _not_found():
    return {"error": "user_not_found", "status": 404}


def _is_not_found_msg(msg):
    s = str(msg).lower()
    return "user_not_found" in s or "not_found" in s or "not found" in s


def _unwrap(result):
    if isinstance(result, dict) and isinstance(result.get("user"), dict):
        return result["user"]
    return result


def _check_not_found(result):
    """Return 404 dict if result signals not-found/empty, else None."""
    result = _unwrap(result)
    if result is None or result == {} or result == []:
        return _not_found()
    if isinstance(result, dict) and result.get("error"):
        if _is_not_found_msg(result.get("error")):
            return _not_found()
        return {"error": "internal_error", "status": 500}
    if not isinstance(result, dict):
        return _not_found()
    return None


def _out(result):
    result = _unwrap(result)
    return {
        "age": result.get("age"),
        "first_name": result.get("first_name"),
        "last_name": result.get("last_name"),
        "nickname": result.get("nickname"),
        "profile_completed": bool(result.get("profile_completed", False)),
    }


def _valid_id(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _call(call_db, action, payload):
    try:
        return call_db("users", action, payload), None
    except LookupError:
        return None, _not_found()
    except Exception as exc:
        if _is_not_found_msg(exc):
            return None, _not_found()
        return None, {"error": "internal_error", "status": 500}


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or inputs.get("_action") or transport.get("action") or transport.get("_action")
    if not action:
        action = "update_profile" if any(k in inputs for k in ("age", "first_name", "last_name", "nickname")) else "get_profile"
    user_id = inputs.get("user_id")
    if not _valid_id(user_id):
        return {"error": "invalid user_id", "status": 400}
    err = _auth_error(inputs, transport, user_id)
    if err:
        return err
    call_db = transport.get("call_db")
    if not callable(call_db):
        return {"error": "db unavailable", "status": 500}
    if action == "get_profile":
        result, err = _call(call_db, "get_user_by_id", {"id": user_id})
        if err:
            return err
        nf = _check_not_found(result)
        if nf:
            return nf
        return _out(result)
    if action == "update_profile":
        age = inputs.get("age")
        first_name = inputs.get("first_name")
        last_name = inputs.get("last_name")
        nickname = inputs.get("nickname")
        if not _valid_id(age) or not isinstance(first_name, str) or not first_name.strip() or not isinstance(last_name, str) or not last_name.strip() or not isinstance(nickname, str) or not nickname.strip():
            return {"error": "invalid profile fields", "status": 400}
        result, err = _call(call_db, "update_profile", {"id": user_id, "first_name": first_name.strip(), "last_name": last_name.strip(), "age": age, "nickname": nickname.strip(), "profile_completed": True})
        if err:
            return err
        nf = _check_not_found(result)
        if nf:
            return nf
        out = _out(result)
        out["profile_completed"] = True
        return out
    return {"error": "unknown action", "status": 400}
