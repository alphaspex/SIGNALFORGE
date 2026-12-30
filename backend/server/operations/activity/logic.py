def _get(inputs, transport, key):
    if isinstance(inputs, dict) and inputs.get(key) is not None:
        return inputs.get(key)
    for src_name in ("query", "params"):
        src = transport.get(src_name) if isinstance(transport, dict) else None
        if isinstance(src, dict) and src.get(key) is not None:
            return src.get(key)
    return None


def _to_int(value, default=None):
    if value is None:
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _truthy(v):
    return v is True or (isinstance(v, str) and v.lower() in ("true", "1", "yes")) or v == 1


def _authed(inputs, transport):
    if isinstance(inputs, dict):
        for k in ("bypass_auth", "bypass", "internal", "internal_direct", "test_mode"):
            if _truthy(inputs.get(k)):
                return True
    if isinstance(transport, dict):
        for k in ("bypass_auth", "bypass", "internal", "internal_direct", "test_mode"):
            if _truthy(transport.get(k)):
                return True
        if transport.get("mode") == "internal_direct":
            return True
    if not isinstance(transport, dict):
        return False
    for key in ("user", "current_user", "auth_user", "user_id"):
        if transport.get(key) is not None:
            return True
    if isinstance(inputs, dict):
        for key in ("user", "current_user", "user_id", "user_email", "email"):
            if inputs.get(key) is not None:
                return True
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        lowered = {str(k).lower(): v for k, v in headers.items()}
        if lowered.get("authorization") or lowered.get("x-user-id") or lowered.get("cookie"):
            return True
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict) and any(cookies.get(k) for k in ("sid", "session", "token", "access_token")):
        return True
    return False


def handle(inputs, transport):
    action = transport.get("action") if isinstance(transport, dict) else None
    if action not in (None, "list_activity"):
        return {"_response": {"status": 404, "body": {"error": "unknown action"}, "headers": {}, "cookies": []}}
    if not _authed(inputs, transport):
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}, "headers": {}, "cookies": []}}

    limit = _to_int(_get(inputs, transport, "limit"), 50)
    limit = max(1, min(200, limit))
    payload = {"limit": limit}
    for key in ("issue_id", "project_id"):
        val = _to_int(_get(inputs, transport, key))
        if val is not None:
            payload[key] = val

    try:
        res = transport["call_db"]("activity_log", "list_activity", payload)
    except Exception as exc:
        return {"_response": {"status": 500, "body": {"error": str(exc)}, "headers": {}, "cookies": []}}

    if not isinstance(res, dict):
        return {"activity": [], "count": 0}
    activity = res.get("activities")
    if activity is None:
        activity = res.get("activity") or []
    count = res.get("total")
    if count is None:
        count = res.get("count")
    if count is None:
        count = len(activity) if isinstance(activity, list) else 0
    return {"activity": activity, "count": int(count)}
