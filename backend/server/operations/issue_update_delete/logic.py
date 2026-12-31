import hashlib

STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg, "ok": False}, "headers": {}, "cookies": []}}

def _token(transport):
    cookies = transport.get("cookies") or {}
    for k in ("sid", "session", "session_id", "token"):
        if cookies.get(k):
            return cookies[k]
    headers = transport.get("headers") or {}
    auth = headers.get("authorization") or headers.get("Authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return headers.get("x-session-token") or headers.get("x-session-id") or None

def _user(transport):
    tok = _token(transport)
    if not tok:
        return None
    candidates = [hashlib.sha256(str(tok).encode()).hexdigest(), str(tok)]
    for cand in candidates:
        try:
            s = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": cand})
        except Exception:
            continue
        if s and s.get("found") and s.get("user_id"):
            try:
                u = transport["call_db"]("users", "get_user_by_id", {"id": s["user_id"]})
                if u and u.get("id"):
                    return u
            except Exception:
                return {"id": s["user_id"]}
            return {"id": s["user_id"]}
    return None

def _log(transport, user, action, entity_id, old, new, summary):
    try:
        transport["call_db"]("activity_log", "create_activity", {
            "action": action, "actor_id": (user or {}).get("id"),
            "actor_email": (user or {}).get("email"), "entity_type": "issue",
            "entity_id": entity_id, "old_values": old or {}, "new_values": new or {},
            "summary": summary,
        })
    except Exception:
        pass

def handle(inputs, transport):
    inputs = inputs or {}
    params = transport.get("params") or {}
    action = transport.get("action")
    user = _user(transport)
    if not user:
        return _err(401, "Authentication required")
    issue_id = inputs.get("id") or params.get("id")
    if not issue_id:
        return _err(400, "id is required")
    try:
        got = transport["call_db"]("issues", "get_issue", {"id": issue_id})
        old = (got or {}).get("issue") or {}
    except Exception:
        return _err(404, "Issue not found")
    if not old:
        return _err(404, "Issue not found")

    if action == "delete_issue":
        try:
            res = transport["call_db"]("issues", "delete_issue", {"id": issue_id})
        except Exception as e:
            return _err(404, str(e) or "Issue not found")
        _log(transport, user, "deleted", issue_id, old, {}, f"Issue {old.get('title') or issue_id} deleted")
        success = bool((res or {}).get("success", True))
        return {"id": issue_id, "ok": success, "success": success}

    # update_issue: ALWAYS pass ALL optional keys explicitly (None when absent)
    payload = {"id": issue_id, "assignee?": inputs.get("assignee"), "assignee_id?": inputs.get("assignee_id"), "creator_id?": inputs.get("creator_id"), "description?": inputs.get("description"), "priority?": inputs.get("priority"), "project_id?": inputs.get("project_id"), "status?": inputs.get("status"), "title?": inputs.get("title")}
    if payload["status?"] is not None:
        v = str(payload["status?"]).strip().lower()
        if v not in STATUSES:
            return _err(400, "Invalid status")
        payload["status?"] = v
    if payload["priority?"] is not None:
        v = str(payload["priority?"]).strip().lower()
        if v not in PRIORITIES:
            return _err(400, "Invalid priority")
        payload["priority?"] = v
    if payload["title?"] is not None and not str(payload["title?"]).strip():
        return _err(400, "title cannot be empty")
    plain = {k.rstrip("?"): v for k, v in payload.items() if v is not None}
    try:
        res = transport["call_db"]("issues", "update_issue", payload)
    except Exception as e:
        return _err(400, str(e) or "Update failed")
    issue = (res or {}).get("issue") or {**old, **plain}
    changed_old = {k: old.get(k) for k in plain if k != "id"}
    changed_new = {k: issue.get(k, plain.get(k)) for k in plain if k != "id"}
    if plain.get("status") and old.get("status") != plain.get("status"):
        act = "status_changed"
        summary = f"Issue status changed from {old.get('status')} to {plain.get('status')}"
    elif plain.get("project_id") and old.get("project_id") != plain.get("project_id"):
        act = "moved"
        summary = f"Issue moved from project {old.get('project_id')} to {plain.get('project_id')}"
    else:
        act = "updated"
        summary = f"Issue {issue.get('title') or issue_id} updated"
    _log(transport, user, act, issue_id, changed_old, changed_new, summary)
    return {"issue": issue, "ok": True}
