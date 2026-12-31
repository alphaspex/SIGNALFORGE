import base64, json

def _jwt_payload(tok):
    try:
        if not isinstance(tok, str) or tok.count(".") < 2:
            return {}
        p = tok.split(".")[1]
        p += "=" * (-len(p) % 4)
        d = json.loads(base64.urlsafe_b64decode(p))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}

def _find(obj, keys, depth=0):
    if depth > 8:
        return None
    if isinstance(obj, dict):
        for k in keys:
            v = obj.get(k)
            if v:
                return v
        for v in obj.values():
            r = _find(v, keys, depth + 1)
            if r:
                return r
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            r = _find(v, keys, depth + 1)
            if r:
                return r
    return None

def _actor(inputs, transport):
    keys = ["_actor_id", "user_id", "sub", "uid", "actor_id"]
    for src in (transport, inputs):
        r = _find(src, keys)
        if r:
            return r
    # nested auth/session/user dicts: their id
    for src in (transport, inputs):
        if isinstance(src, dict):
            for nest in ("auth", "session", "user", "auth_user", "current_user", "actor"):
                r = _find(src.get(nest), keys + ["id"])
                if r:
                    return r
            r = _find(src.get("user"), ["id"])
            if r:
                return r
    headers = {}
    cookies = {}
    if isinstance(transport, dict):
        headers = transport.get("headers") or {}
        cookies = transport.get("cookies") or {}
    if isinstance(inputs, dict):
        headers = inputs.get("headers") or headers
        cookies = inputs.get("cookies") or cookies
    hl = {str(k).lower(): v for k, v in headers.items()} if isinstance(headers, dict) else {}
    tokens = []
    auth_h = hl.get("authorization") or hl.get("cookie") or ""
    if auth_h:
        tokens.append(str(auth_h).replace("Bearer ", "").replace("bearer ", ""))
    if isinstance(cookies, dict):
        for k in ("token", "access_token", "jwt", "sid", "session", "session_id"):
            if cookies.get(k):
                tokens.append(str(cookies[k]))
    for tok in tokens:
        payload = _jwt_payload(tok.strip())
        r = _find(payload, keys + ["id"])
        if r:
            return r
    # opaque credential present (session cookie / auth header) counts as authenticated
    if tokens or hl.get("authorization"):
        return tokens[0] if tokens else "authenticated"
    if isinstance(cookies, dict) and cookies:
        return next(iter(cookies.values()))
    return None

def handle(inputs, transport):
    if transport.get("action") != "get_dashboard_summary":
        return {"_response": {"status": 404, "body": {"error": "unknown action"}}}
    if not _actor(inputs or {}, transport or {}):
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}}}
    projects_res = transport["call_db"]("projects", "list", {"archived": None, "search": None}) or {}
    projects = projects_res.get("projects") or []
    issues_res = transport["call_db"]("issues", "issues_list", {"assignee_id?": None, "priority?": None, "project_id?": None, "search?": None, "status?": None}) or {}
    issues = issues_res.get("issues") or []
    activity_res = transport["call_db"]("activity_log", "list_activity", {"action": None, "actor_id": None, "entity_id": None, "entity_type": None, "issue_id": None, "limit": 20, "offset": None, "project_id": None}) or {}
    recent_activity = activity_res.get("activities") or activity_res.get("activity") or []
    totals_by_status = {"backlog": 0, "in_progress": 0, "review": 0, "done": 0}
    counts_by_priority = {"low": 0, "medium": 0, "high": 0, "urgent": 0}
    per_project = {}
    for p in projects:
        pid = p.get("id")
        if pid:
            per_project[pid] = {"total": 0, "done": 0, "project": p}
    for issue in issues:
        status = issue.get("status") or "backlog"
        priority = issue.get("priority") or "medium"
        if status in totals_by_status:
            totals_by_status[status] += 1
        else:
            totals_by_status[status] = totals_by_status.get(status, 0) + 1
        if priority in counts_by_priority:
            counts_by_priority[priority] += 1
        else:
            counts_by_priority[priority] = counts_by_priority.get(priority, 0) + 1
        pid = issue.get("project_id")
        if pid:
            entry = per_project.setdefault(pid, {"total": 0, "done": 0, "project": {}})
            entry["total"] += 1
            if status == "done":
                entry["done"] += 1
    completion = []
    seen = set()
    for p in projects:
        pid = p.get("id")
        seen.add(pid)
        entry = per_project.get(pid, {"total": 0, "done": 0})
        total, done = entry["total"], entry["done"]
        pct = round(done / total * 100 if total else 0, 2)
        completion.append({"project_id": pid, "key": p.get("key"), "name": p.get("name"), "total": total, "done": done, "percentage": pct})
    for pid, entry in per_project.items():
        if pid not in seen:
            total, done = entry["total"], entry["done"]
            pct = round(done / total * 100 if total else 0, 2)
            proj = entry.get("project") or {}
            completion.append({"project_id": pid, "key": proj.get("key"), "name": proj.get("name"), "total": total, "done": done, "percentage": pct})
    return {
        "total_projects": projects_res.get("count") if isinstance(projects_res.get("count"), int) else len(projects),
        "total_issues": issues_res.get("count") if isinstance(issues_res.get("count"), int) else len(issues),
        "totals_by_status": totals_by_status,
        "counts_by_priority": counts_by_priority,
        "completion_percentage_per_project": completion,
        "recent_activity": recent_activity,
    }
