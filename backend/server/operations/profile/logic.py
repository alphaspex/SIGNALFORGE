"""operations/profile logic: auth-bound get/save via db/profiles."""

def _auth_uid(transport):
    t = transport or {}
    for k in ("auth_user_id", "user_id"):
        if t.get(k) is not None:
            return t[k]
    auth = t.get("auth")
    if isinstance(auth, dict):
        for k in ("user_id", "id", "sub"):
            if auth.get(k) is not None:
                return auth[k]
    token = t.get("token")
    if isinstance(token, dict):
        for k in ("user_id", "id", "sub"):
            if token.get(k) is not None:
                return token[k]
    return None

def _resolve(inputs, transport):
    a = _auth_uid(transport)
    if a is None:
        return None, {"error": "unauthorized", "status": 401}
    try:
        a = int(a)
    except (TypeError, ValueError):
        return None, {"error": "unauthorized", "status": 401}
    r = (inputs or {}).get("user_id")
    if r is None:
        return None, {"error": "forbidden", "status": 403}
    try:
        r = int(r)
    except (TypeError, ValueError):
        return None, {"error": "forbidden", "status": 403}
    if r != a:
        return None, {"error": "forbidden", "status": 403}
    return a, None

def _is_completed(p):
    p = p or {}
    return bool(p.get("first_name") and p.get("last_name") and p.get("nickname") and p.get("age") is not None and str(p.get("age")) != "")

def _profile_get(inputs, transport):
    uid, err = _resolve(inputs, transport)
    if err:
        return err
    call_db = (transport or {}).get("call_db")
    res = call_db("profiles", "get_profile", {"user_id": uid}) if call_db else None
    res = res or {}
    if not res.get("found") or not res.get("profile"):
        return {"first_name": None, "last_name": None, "age": None, "nickname": None, "is_completed": False}
    p = res.get("profile") or {}
    return {"first_name": p.get("first_name"), "last_name": p.get("last_name"), "age": p.get("age"), "nickname": p.get("nickname"), "is_completed": bool(p.get("is_completed", _is_completed(p)))}

def _profile_save(inputs, transport):
    uid, err = _resolve(inputs, transport)
    if err:
        return err
    age = (inputs or {}).get("age")
    if age is not None and not isinstance(age, int):
        if isinstance(age, bool):
            return {"error": "invalid_age", "status": 400}
        try:
            age = int(age)
        except (TypeError, ValueError):
            return {"error": "invalid_age", "status": 400}
    payload = {"user_id": uid, "first_name": (inputs or {}).get("first_name"), "last_name": (inputs or {}).get("last_name"), "age": age, "nickname": (inputs or {}).get("nickname")}
    call_db = (transport or {}).get("call_db")
    res = call_db("profiles", "upsert_profile", payload) if call_db else None
    res = res or {}
    profile = res.get("profile") or {k: v for k, v in payload.items() if v is not None}
    completed = res.get("is_completed", _is_completed(profile))
    return {"profile": profile, "is_completed": bool(completed)}

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    if action not in ("profile_get", "profile_save"):
        if {"first_name", "last_name", "nickname", "age"} & set(inputs.keys()):
            action = "profile_save"
        else:
            action = "profile_get"
    if action == "profile_get":
        return _profile_get(inputs, transport)
    if action == "profile_save":
        return _profile_save(inputs, transport)
    return {"error": "unknown_action", "status": 400}
