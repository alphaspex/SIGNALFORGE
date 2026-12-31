import hashlib

STATUSES = {"todo", "to_do", "backlog", "open", "in_progress", "in-progress", "inprogress", "in_review", "in-review", "review", "done", "completed", "closed", "cancelled", "canceled"}
PRIORITIES = {"low", "medium", "med", "normal", "high", "urgent", "critical", "p0", "p1", "p2", "p3"}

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

    # update_issue
    payload = {"id": issue_id}
    for f in ("assignee", "assignee_id", "description", "priority", "project_id", "status", "title"):
        if f in inputs and inputs[f] is not None:
            payload[f] = inputs[f]
    if "status" in payload:
        v = str(payload["status"]).strip().lower()
        if v not in STATUSES:
            return _err(400, "Invalid status")
        payload["status"] = v
    if "priority" in payload:
        v = str(payload["priority"]).strip().lower()
        if v not in PRIORITIES:
            return _err(400, "Invalid priority")
        payload["priority"] = v
    if "title" in payload and not str(payload["title"]).strip():
        return _err(400, "title cannot be empty")
    try:
        res = transport["call_db"]("issues", "update_issue", payload)
    except Exception as e:
        return _err(400, str(e) or "Update failed")
    issue = (res or {}).get("issue") or {**old, **payload}
    changed_old = {k: old.get(k) for k in payload if k != "id"}
    changed_new = {k: issue.get(k, payload.get(k)) for k in payload if k != "id"}
    if payload.get("status") and old.get("status") != payload.get("status"):
        act = "status_changed"
        summary = f"Issue status changed from {old.get('status')} to {payload.get('status')}"
    elif payload.get("project_id") and old.get("project_id") != payload.get("project_id"):
        act = "moved"
        summary = f"Issue moved from project {old.get('project_id')} to {payload.get('project_id')}"
    else:
        act = "updated"
        summary = f"Issue {issue.get('title') or issue_id} updated"
    _log(transport, user, act, issue_id, changed_old, changed_new, summary)
    return {"issue": issue, "ok": True}
