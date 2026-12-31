def _int(v, default):
    try:
        return int(v)
    except Exception:
        return default


def handle(inputs, transport):
    inputs = inputs or {}
    query = transport.get("query") or {}
    params = transport.get("params") or {}
    merged = {**query, **params, **inputs}

    limit = max(1, min(_int(merged.get("limit"), 50), 200))
    offset = max(0, _int(merged.get("offset"), 0))

    payload = {"limit": limit, "offset": offset}
    for key in ("issue_id", "project_id"):
        if merged.get(key):
            payload[key] = merged[key]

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
