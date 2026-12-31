def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _actor(inputs, transport):
    for k in ("actor_id", "user_id", "current_user_id", "created_by"):
        if inputs.get(k):
            return str(inputs[k])
    for src in ("user", "auth", "session", "current_user"):
        v = transport.get(src)
        if isinstance(v, dict):
            for k in ("id", "user_id", "actor_id"):
                if v.get(k):
                    return str(v[k])
        elif v:
            return str(v)
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        lower = {str(k).lower(): v for k, v in headers.items()}
        for k in ("x-user-id", "x-user", "user-id", "user_id", "actor-id", "actor_id", "authorization"):
            if lower.get(k):
                val = str(lower[k])
                # Authorization may be "Bearer <id>" in tests; keep raw if no actor elsewhere
                return val[7:].strip() if k == "authorization" and val.lower().startswith("bearer ") else val
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("user_id", "uid", "actor_id", "session_user_id"):
            if cookies.get(k):
                return str(cookies[k])
    return None


def _log(transport, action, actor, issue_id, project_id, old_values, new_values, details):
    try:
        transport["call_db"]("activity_log", "create_activity", {
            "action": action,
            "actor_id": actor,
            "details": details,
            "entity_id": issue_id,
            "entity_type": "issue",
            "issue_id": issue_id,
            "new_values": new_values or {},
            "old_values": old_values or {},
            "project_id": project_id,
        })
    except Exception:
        pass


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    params = transport.get("params") or {}
    actor = _actor(inputs, transport)
    if not actor:
        return _err(401, "unauthorized")
    issue_id = inputs.get("id") or params.get("id")
    if not issue_id:
        return _err(400, "id is required")
    issue_id = str(issue_id)

    try:
        old_res = transport["call_db"]("issues", "issues_get", {"id": issue_id})
    except Exception:
        return _err(404, "issue not found")
    old = (old_res or {}).get("issue") if isinstance(old_res, dict) else None
    if not old and isinstance(old_res, dict) and old_res.get("id"):
        old = old_res
    if not old:
        return _err(404, "issue not found")

    if action == "delete_issue":
        try:
            res = transport["call_db"]("issues", "issues_delete", {"id": issue_id})
        except Exception as e:
            return _err(404, str(e) or "issue not found")
        _log(transport, "issue_deleted", actor, issue_id, old.get("project_id"), old, {}, "Issue deleted")
        return {"deleted": bool((res or {}).get("deleted", True)), "id": str((res or {}).get("id") or issue_id)}

    if action == "update_issue":
        valid_status = {"todo", "open", "backlog", "in_progress", "in-progress", "in progress", "review", "done", "closed", "resolved"}
        valid_priority = {"low", "medium", "high", "critical", "urgent"}
        if inputs.get("status") is not None and str(inputs["status"]).lower() not in valid_status:
            return _err(400, "invalid status")
        if inputs.get("priority") is not None and str(inputs["priority"]).lower() not in valid_priority:
            return _err(400, "invalid priority")

        fields = ["assignee_id", "description", "priority", "project_id", "status", "title"]
        payload = {"id": issue_id}
        new_values, old_values = {}, {}
        for f in fields:
            if f in inputs and inputs[f] is not None:
                payload[f] = inputs[f]
                new_values[f] = inputs[f]
                old_values[f] = old.get(f)
        try:
            res = transport["call_db"]("issues", "issues_update", payload)
        except Exception as e:
            return _err(400, str(e) or "update failed")
        issue = (res or {}).get("issue") or {}
        status_changed = "status" in new_values and str(new_values["status"]) != str(old.get("status"))
        project_changed = "project_id" in new_values and str(new_values["project_id"]) != str(old.get("project_id"))
        moved = status_changed or project_changed
        log_action = "issue_moved" if moved else "issue_updated"
        project_id = new_values.get("project_id") or old.get("project_id") or issue.get("project_id")
        _log(transport, log_action, actor, issue_id, project_id, old_values, new_values, "Issue moved" if moved else "Issue updated")
        return {"issue": issue}

    return _err(400, "unknown action")
