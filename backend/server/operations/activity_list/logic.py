def _int(v):
    try:
        return int(v) if v is not None and v != "" else None
    except Exception:
        return None


def _extract_token(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    headers = transport.get("headers") or {}
    low = {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        auth = low.get("authorization")
        if isinstance(auth, str) and auth.strip():
            a = auth.strip()
            if a.lower().startswith("bearer "):
                if a[7:].strip():
                    return a[7:].strip()
            else:
                return a
        for k in ("token", "reg_token", "access_token", "x-token", "x-auth-token"):
            if low.get(k):
                return low.get(k)
        cookie_hdr = low.get("cookie") or ""
        if isinstance(cookie_hdr, str) and cookie_hdr:
            parts = {}
            for chunk in cookie_hdr.split(";"):
                if "=" in chunk:
                    kk, vv = chunk.split("=", 1)
                    parts[kk.strip().lower()] = vv.strip()
            for k in ("session", "token", "access_token", "jwt", "sid", "session_id"):
                if parts.get(k):
                    return parts.get(k)
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("session", "token", "access_token", "JWT", "jwt", "sid", "session_id"):
            if cookies.get(k):
                return cookies.get(k)
    for src in (inputs, transport.get("query") or {}, transport.get("params") or {}, transport):
        if isinstance(src, dict):
            for k in ("token", "reg_token", "access_token"):
                if src.get(k):
                    return src.get(k)
    return None


def _actor_id(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    for src in (inputs, transport, transport.get("params") or {}, transport.get("query") or {}):
        if isinstance(src, dict):
            for k in ("_actor_id", "actor_id", "_user_id", "user_id", "current_user_id", "_auth_user_id", "auth_user_id", "authenticated_user_id"):
                if src.get(k):
                    return src.get(k)
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        for k in ("x-actor-id", "x-user-id", "x-user_id"):
            if low.get(k):
                return low.get(k)
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("user_id", "actor_id", "uid", "_actor_id"):
            if cookies.get(k):
                return cookies.get(k)
    return _extract_token(inputs, transport)


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    if not _actor_id(inputs, transport):
        return {"_response": {"status": 401, "body": {"error": "Authentication required"}, "headers": {}, "cookies": []}}
    query = transport.get("query") or {}
    params = transport.get("params") or {}
    merged = {**query, **params, **inputs}
    limit = _int(merged.get("limit"))
    if limit is not None:
        limit = max(1, min(limit, 200))
    offset = _int(merged.get("offset"))
    if offset is not None:
        offset = max(0, offset)
    payload = {
        "action": None,
        "actor_id": None,
        "entity_id": None,
        "entity_type": None,
        "issue_id": merged.get("issue_id") or None,
        "limit": limit,
        "offset": offset,
        "project_id": merged.get("project_id") or None,
    }
    result = transport["call_db"]("activity_log", "list_activity", payload) or {}
    activities = result.get("activities") or []
    total = result.get("total", len(activities))
    caches = {"users": {}, "projects": {}, "issues": {}}
    for act in activities:
        if not isinstance(act, dict):
            continue
        actor_id = act.get("actor_id")
        if actor_id and actor_id not in caches["users"]:
            try:
                user = transport["call_db"]("users", "get_user_by_id", {"id": actor_id}) or {}
                caches["users"][actor_id] = user if user.get("found") else None
            except Exception:
                caches["users"][actor_id] = None
        user = caches["users"].get(actor_id) if actor_id else None
        if user:
            if user.get("display_name"):
                act["actor_display_name"] = user["display_name"]
            if user.get("email"):
                act["actor_email"] = user["email"]
        project_id = act.get("project_id")
        if project_id and project_id not in caches["projects"]:
            try:
                res = transport["call_db"]("projects", "get", {"id": project_id}) or {}
                caches["projects"][project_id] = res.get("project") or None
            except Exception:
                caches["projects"][project_id] = None
        project = caches["projects"].get(project_id) if project_id else None
        if project and project.get("name"):
            act["project_name"] = project["name"]
        issue_id = act.get("issue_id")
        if issue_id and issue_id not in caches["issues"]:
            try:
                res = transport["call_db"]("issues", "issues_get", {"id": issue_id}) or {}
                caches["issues"][issue_id] = res.get("issue") or None
            except Exception:
                caches["issues"][issue_id] = None
        issue = caches["issues"].get(issue_id) if issue_id else None
        if issue and issue.get("title"):
            act["issue_title"] = issue["title"]
    return {"activities": activities, "total": int(total)}
