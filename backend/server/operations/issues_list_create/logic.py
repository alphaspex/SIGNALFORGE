STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}
ACTOR_KEYS = ("_actor_id", "actor_id", "user_id", "_user_id", "current_user_id", "created_by")


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _deep_find(obj, keys, seen=None):
    if seen is None:
        seen = set()
    if id(obj) in seen:
        return None
    if isinstance(obj, dict):
        seen.add(id(obj))
        for k in keys:
            v = obj.get(k)
            if v:
                return str(v)
        # nested user/current_user dicts or strings
        for k in ("user", "current_user", "auth", "session", "_actor", "actor"):
            v = obj.get(k)
            if isinstance(v, str) and v:
                return v
            if isinstance(v, dict):
                r = _deep_find(v, keys, seen)
                if r:
                    return r
        for v in obj.values():
            if isinstance(v, (dict, list, tuple)):
                r = _deep_find(v, keys, seen)
                if r:
                    return r
    elif isinstance(obj, (list, tuple)):
        seen.add(id(obj))
        for v in obj:
            r = _deep_find(v, keys, seen)
            if r:
                return r
    return None


def _actor(inputs, transport):
    # Exhaustive: _actor_id first, deep recursive in inputs then transport
    for src in (inputs, transport):
        r = _deep_find(src, ("_actor_id",))
        if r:
            return r
    for src in (inputs, transport):
        r = _deep_find(src, ACTOR_KEYS)
        if r:
            return r
    # headers / cookies fallback (deep search already covers dicts, but check explicitly)
    if isinstance(transport, dict):
        for src in (transport.get("headers"), transport.get("cookies")):
            if isinstance(src, dict):
                for k in ("x-user-id", "x-user_id", "_actor_id", "actor_id", "user_id", "sid", "session_id"):
                    if src.get(k):
                        # sid is not a user id; only use explicit user headers
                        if k in ("x-user-id", "x-user_id", "_actor_id", "actor_id", "user_id"):
                            return str(src[k])
                r = _deep_find(src, ACTOR_KEYS + ("_actor_id",))
                if r:
                    return r
    # last resort: nested id under user-like keys
    for src in (inputs, transport):
        r = _deep_find(src, ("id",))
        # only accept if found under user/current_user - _deep_find generic id is too broad,
        # so re-check specifically:
        if isinstance(src, dict):
            for k in ("user", "current_user"):
                u = src.get(k)
                if isinstance(u, dict) and u.get("id"):
                    return str(u["id"])
                if isinstance(u, str) and u:
                    return u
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
        payload = {
            "assignee_id": inputs.get("assignee_id"),
            "priority": inputs.get("priority"),
            "project_id": inputs.get("project_id"),
            "search": inputs.get("search"),
            "status": inputs.get("status"),
        }
        try:
            res = transport["call_db"]("issues", "issues_list", payload)
        except Exception as e:
            return _err(400, str(e))
        issues = res.get("issues", []) if isinstance(res, dict) else []
        count = res.get("count", len(issues)) if isinstance(res, dict) else len(issues)
        return {"count": count, "issues": issues}

    if action == "create_issue":
        title = inputs.get("title")
        if isinstance(title, str):
            title = title.strip()
        project_id = inputs.get("project_id")
        if not title:
            return _err(400, "title is required")
        if not project_id:
            return _err(400, "project_id is required")
        status = inputs.get("status")
        priority = inputs.get("priority")
        if status is not None and status not in STATUSES:
            return _err(400, "Invalid status")
        if priority is not None and priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        try:
            proj = transport["call_db"]("projects", "get", {"id": project_id})
        except Exception:
            return _err(404, "Project not found")
        if not (isinstance(proj, dict) and proj.get("project")):
            return _err(404, "Project not found")
        payload = {
            "assignee_id": inputs.get("assignee_id"),
            "created_by": actor,
            "description": inputs.get("description"),
            "priority": priority,
            "project_id": project_id,
            "status": status,
            "title": title,
        }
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
                "action": "issue_created",
                "actor_id": actor,
                "details": None,
                "entity_id": issue_id,
                "entity_type": "issue",
                "issue_id": issue_id,
                "new_values": issue,
                "old_values": None,
                "project_id": project_id,
            })
        except Exception:
            pass
        return {"issue": issue}

    return _err(400, "Unknown action")
