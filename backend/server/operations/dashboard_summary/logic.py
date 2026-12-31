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

def _extract_token(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    headers = transport.get("headers") or inputs.get("headers") or {}
    hl = {str(k).lower(): v for k, v in headers.items()} if isinstance(headers, dict) else {}
    # Authorization: Bearer <tok> or raw <tok>
    auth = hl.get("authorization") or hl.get("auth") or ""
    if auth:
        s = str(auth).strip()
        if s.lower().startswith("bearer "):
            s = s[7:].strip()
        if s:
            return s
    # Cookie header string: session/token/access_token/JWT/...
    cookie_h = hl.get("cookie") or ""
    if cookie_h:
        parts = {}
        for chunk in str(cookie_h).split(";"):
            if "=" in chunk:
                k, v = chunk.split("=", 1)
                parts[k.strip().lower()] = v.strip()
        for k in ("session", "token", "access_token", "jwt", "reg_token", "sid", "session_id"):
            if parts.get(k):
                return parts[k]
    # Cookies dict
    cookies = transport.get("cookies") or inputs.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("session", "token", "access_token", "jwt", "JWT", "reg_token", "sid", "session_id"):
            if cookies.get(k):
                return str(cookies[k])
        # case-insensitive cookie keys
        cl = {str(k).lower(): v for k, v in cookies.items()}
        for k in ("session", "token", "access_token", "jwt", "reg_token"):
            if cl.get(k):
                return str(cl[k])
    # Header token/reg_token/access_token
    for k in ("token", "reg_token", "access_token", "x-token", "x-access-token", "jwt"):
        if hl.get(k):
            return str(hl[k]).strip()
    # Query
    for src in (transport.get("query"), inputs.get("query"), transport.get("params"), inputs.get("params")):
        if isinstance(src, dict):
            for k in ("token", "reg_token", "access_token", "jwt"):
                if src.get(k):
                    return str(src[k])
    # Body / inputs token/reg_token/access_token (incl. raw_body)
    for src in (inputs, transport.get("raw_body"), transport.get("body")):
        if isinstance(src, dict):
            for k in ("token", "reg_token", "access_token", "jwt"):
                if src.get(k):
                    return str(src[k])
            r = _find(src, ["token", "reg_token", "access_token"])
            if r:
                return str(r)
    return None

def _actor(inputs, transport):
    tok = _extract_token(inputs, transport)
    if tok:
        payload = _jwt_payload(tok)
        r = _find(payload, ["_actor_id", "user_id", "sub", "uid", "actor_id", "id"])
        return r or tok
    keys = ["_actor_id", "user_id", "sub", "uid", "actor_id"]
    for src in (transport, inputs):
        r = _find(src, keys)
        if r:
            return r
    return None

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    if transport.get("action") != "get_dashboard_summary":
        return {"_response": {"status": 404, "body": {"error": "unknown action"}}}
    if not _extract_token(inputs, transport) and not _actor(inputs, transport):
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
        totals_by_status[status] = totals_by_status.get(status, 0) + 1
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
        completion.append({"project_id": pid, "key": p.get("key"), "name": p.get("name"), "total": total, "done": done, "percentage": round(done / total * 100 if total else 0, 2)})
    for pid, entry in per_project.items():
        if pid not in seen:
            total, done = entry["total"], entry["done"]
            proj = entry.get("project") or {}
            completion.append({"project_id": pid, "key": proj.get("key"), "name": proj.get("name"), "total": total, "done": done, "percentage": round(done / total * 100 if total else 0, 2)})
    return {
        "total_projects": projects_res.get("count") if isinstance(projects_res.get("count"), int) else len(projects),
        "total_issues": issues_res.get("count") if isinstance(issues_res.get("count"), int) else len(issues),
        "totals_by_status": totals_by_status,
        "counts_by_priority": counts_by_priority,
        "completion_percentage_per_project": completion,
        "recent_activity": recent_activity,
    }
