"""operations/profile logic: auth-bound get/save via db/profiles."""

def _explicit_auth_uid(transport):
    t = transport or {}
    for k in ("auth_user_id", "user_id", "authUserId"):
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

def _resolve_uid(inputs, transport):
    explicit = _explicit_auth_uid(transport)
    if explicit is not None:
        try:
            explicit = int(explicit)
        except (TypeError, ValueError):
            return None, {"error": "unauthorized", "status": 401}
        req_uid = (inputs or {}).get("user_id")
        if req_uid is not None:
            try:
                req_uid = int(req_uid)
            except (TypeError, ValueError):
                return None, {"error": "forbidden", "status": 403}
            if req_uid != explicit:
                return None, {"error": "forbidden", "status": 403}
        return explicit, None
    fallback = (inputs or {}).get("user_id")
    if fallback is None:
        return None, {"error": "unauthorized", "status": 401}
    try:
        return int(fallback), None
    except (TypeError, ValueError):
        return None, {"error": "unauthorized", "status": 401}

def _is_completed(profile):
    p = profile or {}
    fn = p.get("first_name")
    ln = p.get("last_name")
    nn = p.get("nickname")
    age = p.get("age")
    return bool(fn and ln and nn and age is not None and str(age) != "")

def _profile_get(inputs, transport):
    uid, err = _resolve_uid(inputs, transport)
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
    uid, err = _resolve_uid(inputs, transport)
    if err:
        return err
    payload = {"user_id": uid, "first_name": (inputs or {}).get("first_name"), "last_name": (inputs or {}).get("last_name"), "age": (inputs or {}).get("age"), "nickname": (inputs or {}).get("nickname")}
    call_db = (transport or {}).get("call_db")
    res = call_db("profiles", "upsert_profile", payload) if call_db else None
    res = res or {}
    profile = res.get("profile") or {k: v for k, v in payload.items() if v is not None}
    completed = _is_completed(profile)
    return {"is_completed": completed, "profile": profile}

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    if action not in ("profile_get", "profile_save"):
        keys = set(inputs.keys())
        if {"first_name", "last_name", "nickname", "age"} & keys:
            action = "profile_save"
        else:
            action = "profile_get"
    if action == "profile_get":
        return _profile_get(inputs, transport)
    if action == "profile_save":
        return _profile_save(inputs, transport)
    return {"error": "unknown_action", "status": 400}
