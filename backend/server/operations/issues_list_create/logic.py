import hashlib, re

STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _data(inputs, transport):
    d = {}
    for src in (inputs or {}, transport.get("query") or {}, transport.get("params") or {}):
        if isinstance(src, dict):
            d.update(src)
    body = transport.get("raw_body")
    if isinstance(body, dict):
        d.update(body)
    return d

def _s(v):
    if v is None:
        return None
    s = str(v).strip()
    return s or None

def _current_user(transport):
    cookies = transport.get("cookies") or {}
    token = None
    for k in ("sid", "session_token", "session", "token", "session_id"):
        if cookies.get(k):
            token = cookies[k]; break
    if not token:
        headers = transport.get("headers") or {}
        auth = headers.get("authorization") or headers.get("Authorization") or ""
        if isinstance(auth, str) and auth.lower().startswith("bearer "):
            token = auth[7:].strip()
    if not token:
        return None
    sess = None
    for cand in (hashlib.sha256(str(token).encode()).hexdigest(), str(token)):
        try:
            sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": cand})
        except Exception:
            sess = None
        if sess and sess.get("user_id") and sess.get("found", True):
            break
        sess = None
    if not sess:
        return None
    try:
        user = transport["call_db"]("users", "get_user_by_id", {"id": str(sess["user_id"])})
    except Exception:
        return None
    if isinstance(user, dict) and isinstance(user.get("user"), dict):
        user = user["user"]
    return user if isinstance(user, dict) and user.get("id") else None

def _norm_status(v):
    s = _s(v)
    if not s:
        return "backlog"
    s = s.lower().replace("-", "_").replace(" ", "_")
    while "__" in s:
        s = s.replace("__", "_")
    return s

def _norm_priority(v):
    s = _s(v)
    return s.lower() if s else "medium"

def _project_id(v):
    if isinstance(v, dict):
        for k in ("id", "key", "project_id"):
            if v.get(k):
                return _s(v[k])
        return None
    if isinstance(v, (list, tuple)) and v:
        return _project_id(v[0])
    return _s(v)

def _plain(v):
    if isinstance(v, dict):
        return {str(k): _plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return str(v)

def handle(inputs, transport):
    action = transport.get("action")
    data = _data(inputs, transport)
    user = _current_user(transport)
    if not user:
        return _err(401, "Authentication required")
    if action == "list":
        status = data.get("status") or None
        priority = data.get("priority") or None
        if status and status not in STATUSES:
            return _err(400, "Invalid status")
        if priority and priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        payload = {"assignee_id?": None, "creator_id?": None, "priority?": priority, "project_id?": data.get("project_id") or None, "search?": data.get("search") or None, "status?": status}
        res = transport["call_db"]("issues", "list_issues", payload)
        return {"issues": res.get("issues", []), "count": res.get("count", len(res.get("issues", [])))}
    if action == "create":
        project_id = _project_id(data.get("project_id"))
        title = _s(data.get("title"))
        if not project_id:
            return _err(400, "project_id is required")
        if not title:
            return _err(400, "title is required")
        status = _norm_status(data.get("status"))
        priority = _norm_priority(data.get("priority"))
        if status not in STATUSES:
            return _err(400, "Invalid status")
        if priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        creator_id = _s(user.get("id"))
        # assignee is display text only; assignee_id only if genuine UUID supplied
        aid = _s(data.get("assignee_id"))
        assignee_id = aid if aid and UUID_RE.match(aid) else None
        payload = {
            "project_id": project_id,
            "title": title,
            "assignee?": _s(data.get("assignee")),
            "assignee_id?": assignee_id,
            "creator_id?": creator_id,
            "description?": _s(data.get("description")),
            "priority?": priority,
            "status?": status,
        }
        try:
            res = transport["call_db"]("issues", "create_issue", payload)
        except Exception as e:
            msg = str(e)
            low = msg.lower()
            if "400" in msg or "invalid" in low or "foreign key" in low or "violates" in low or "not found" in low or "does not exist" in low or "null value" in low:
                return _err(400, msg[:300] or "Invalid payload")
            return _err(500, msg[:300] or "Failed to create issue")
        if not isinstance(res, dict):
            return _err(500, "Failed to create issue")
        issue = res.get("issue") if isinstance(res.get("issue"), dict) else res
        issue_id = _s(issue.get("id") or res.get("id"))
        if issue_id:
            new_values = _plain({
                "id": issue_id, "title": title, "project_id": project_id,
                "status": _s(issue.get("status")) or status,
                "priority": _s(issue.get("priority")) or priority,
                "creator_id": creator_id,
                "assignee": _s(issue.get("assignee")) or payload["assignee?"],
                "description": _s(issue.get("description")) or payload["description?"],
            })
            new_values = {k: v for k, v in new_values.items() if v is not None}
            try:
                transport["call_db"]("activity_log", "create_activity", {
                    "action": "create_issue",
                    "actor_id": creator_id,
                    "actor_email": _s(user.get("email")),
                    "entity_type": "issue",
                    "entity_id": issue_id,
                    "summary": f"Created issue '{title}'",
                    "old_values": {},
                    "new_values": new_values,
                })
            except Exception:
                pass
        return {"issue": issue}
    return _err(400, "Unknown action")
