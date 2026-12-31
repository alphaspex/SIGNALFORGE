STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _actor(inputs, transport):
    sources = [inputs, transport]
    if isinstance(transport, dict):
        for k in ("user", "auth", "session", "current_user"):
            if isinstance(transport.get(k), dict):
                sources.append(transport[k])
    for src in sources:
        if not isinstance(src, dict):
            continue
        for k in ("user_id", "actor_id", "current_user_id", "_user_id", "created_by", "id"):
            v = src.get(k)
            if v:
                return str(v)
        u = src.get("user") or src.get("current_user")
        if isinstance(u, dict) and u.get("id"):
            return str(u["id"])
        if isinstance(u, str) and u:
            return u
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        for k in ("x-user-id", "x-user_id"):
            if headers.get(k):
                return str(headers[k])
    return None


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") if isinstance(transport, dict) else None
    actor = _actor(inputs, transport)
    if not actor:
        return _err(401, "Authentication required")

    if action == "list_issues":
        status = inputs.get("status")
        priority = inputs.get("priority")
        if status is not None and status not in STATUSES:
            return _err(400, "Invalid status")
        if priority is not None and priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        payload = {}
        for k in ("assignee_id", "priority", "project_id", "search", "status"):
            if inputs.get(k) is not None:
                payload[k] = inputs[k]
        try:
            res = transport["call_db"]("issues", "issues_list", payload)
        except Exception as e:
            return _err(400, str(e))
        issues = res.get("issues", []) if isinstance(res, dict) else []
        count = res.get("count", len(issues)) if isinstance(res, dict) else len(issues)
        return {"count": count, "issues": issues}

    if action == "create_issue":
        title = (inputs.get("title") or "").strip() if isinstance(inputs.get("title"), str) else inputs.get("title")
        project_id = inputs.get("project_id")
        if not title:
            return _err(400, "title is required")
        if not project_id:
            return _err(400, "project_id is required")
        status = inputs.get("status") or "backlog"
        priority = inputs.get("priority") or "medium"
        if status not in STATUSES:
            return _err(400, "Invalid status")
        if priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        # Verify project exists
        try:
            proj = transport["call_db"]("projects", "get", {"id": project_id})
        except Exception:
            return _err(404, "Project not found")
        project = proj.get("project") if isinstance(proj, dict) else None
        if not project:
            return _err(404, "Project not found")
        # Optional assignee lookup (do not block creation on lookup shape)
        assignee_id = inputs.get("assignee_id")
        if assignee_id:
            try:
                transport["call_db"]("users", "get_user_by_id", {"id": assignee_id})
            except Exception:
                pass
        payload = {
            "title": title,
            "project_id": project_id,
            "status": status,
            "priority": priority,
            "created_by": actor,
        }
        if inputs.get("description") is not None:
            payload["description"] = inputs["description"]
        if assignee_id is not None:
            payload["assignee_id"] = assignee_id
        try:
            res = transport["call_db"]("issues", "issues_create", payload)
        except Exception as e:
            return _err(400, str(e))
        issue = res.get("issue") if isinstance(res, dict) else res
        if not isinstance(issue, dict):
            issue = {}
        issue_id = issue.get("id")
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "actor_id": actor,
                "action": "issue_created",
                "entity_type": "issue",
                "entity_id": issue_id,
                "issue_id": issue_id,
                "project_id": project_id,
                "new_values": issue,
            })
        except Exception:
            pass
        return {"issue": issue}

    return _err(400, "Unknown action")
