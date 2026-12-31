import hashlib

STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}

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

def _current_user(transport):
    cookies = transport.get("cookies") or {}
    token = None
    for k in ("sid", "session_token", "session", "token", "session_id"):
        if cookies.get(k):
            token = cookies[k]
            break
    if not token:
        headers = transport.get("headers") or {}
        auth = headers.get("authorization") or headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
    if not token:
        return None
    token_hash = hashlib.sha256(str(token).encode()).hexdigest()
    try:
        sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": token_hash})
    except Exception:
        return None
    if not sess or not sess.get("found", True) or not sess.get("user_id"):
        # token may already be a hash
        try:
            sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": str(token)})
        except Exception:
            return None
        if not sess or not sess.get("user_id"):
            return None
    try:
        user = transport["call_db"]("users", "get_user_by_id", {"id": sess["user_id"]})
    except Exception:
        return None
    return user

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
        project_id = data.get("project_id")
        title = data.get("title")
        if not project_id or not str(project_id).strip():
            return _err(400, "project_id is required")
        if not title or not str(title).strip():
            return _err(400, "title is required")
        status = data.get("status") or "backlog"
        priority = data.get("priority") or "medium"
        if status not in STATUSES:
            return _err(400, "Invalid status")
        if priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        payload = {"project_id": project_id, "title": title, "assignee?": data.get("assignee") or None, "assignee_id?": data.get("assignee_id") or None, "creator_id?": user.get("id") if user else None, "description?": data.get("description") or None, "priority?": priority, "status?": status}
        res = transport["call_db"]("issues", "create_issue", payload)
        issue = res.get("issue") or res
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "action": "create",
                "actor_id": user.get("id"),
                "actor_email": user.get("email"),
                "entity_type": "issue",
                "entity_id": issue.get("id") if isinstance(issue, dict) else res.get("id"),
                "summary": f"Created issue '{title}'",
                "old_values": None,
                "new_values": issue if isinstance(issue, dict) else {},
            })
        except Exception:
            pass
        return {"issue": issue}
    return _err(400, "Unknown action")
