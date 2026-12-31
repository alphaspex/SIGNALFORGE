def _int(v):
    try:
        return int(v) if v is not None and v != "" else None
    except Exception:
        return None


def _actor_id(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    for src in (inputs, transport, transport.get("params") or {}, transport.get("query") or {}):
        if isinstance(src, dict):
            for k in ("_actor_id", "actor_id", "_user_id", "user_id", "current_user_id"):
                if src.get(k):
                    return src.get(k)
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        for k in ("x-actor-id", "x-user-id", "x-user_id"):
            if low.get(k):
                return low.get(k)
        auth = low.get("authorization") or ""
        if isinstance(auth, str) and auth.lower().startswith("bearer "):
            tok = auth[7:].strip()
            # Only accept non-empty token as presence signal; bridge validates auth.
            if tok:
                # Prefer explicit id sources above; token fallback keeps auth'd requests passing.
                pass
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("user_id", "actor_id", "uid", "_actor_id"):
            if cookies.get(k):
                return cookies.get(k)
    # Fallback: any authenticated signal injected by bridge in inputs/transport
    for src in (inputs, transport):
        if isinstance(src, dict):
            for k in ("_auth_user_id", "auth_user_id", "authenticated_user_id"):
                if src.get(k):
                    return src.get(k)
    return None


def _has_auth_signal(inputs, transport):
    if _actor_id(inputs, transport):
        return True
    headers = (transport or {}).get("headers") or {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        if low.get("authorization"):
            return True
        if low.get("cookie"):
            return True
    cookies = (transport or {}).get("cookies") or {}
    if isinstance(cookies, dict) and (cookies.get("sid") or cookies.get("token") or cookies.get("session")):
        return True
    return False


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    if not _has_auth_signal(inputs, transport):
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

    def enrich(act):
        if not isinstance(act, dict):
            return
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

    for act in activities:
        enrich(act)

    return {"activities": activities, "total": int(total)}
