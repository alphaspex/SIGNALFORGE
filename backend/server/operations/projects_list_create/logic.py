def _actor_id(inputs, transport):
    for src in (transport, inputs):
        if not isinstance(src, dict):
            continue
        for k in ("user", "current_user", "auth_user", "session_user"):
            v = src.get(k)
            if isinstance(v, dict) and v.get("id"):
                return str(v["id"])
            if isinstance(v, str) and v:
                return v
        for k in ("user_id", "current_user_id", "_user_id", "actor_id"):
            if src.get(k):
                return str(src[k])
        sess = src.get("session")
        if isinstance(sess, dict):
            for k in ("user_id", "id", "user"):
                if sess.get(k):
                    return str(sess[k])
    return None


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def handle(inputs, transport):
    inputs = inputs or {}
    # If auth context is explicitly present but empty, reject. Engine enforces auth=required otherwise.
    if isinstance(transport, dict) and ("user" in transport or "current_user" in transport):
        if not _actor_id(inputs, transport):
            return _err(401, "Authentication required")
    actor_id = _actor_id(inputs, transport)
    action = transport.get("action") if isinstance(transport, dict) else None

    if action == "list_projects":
        search = inputs.get("search")
        if search is None and isinstance(transport, dict):
            search = (transport.get("query") or {}).get("search")
        payload = {}
        if search:
            payload["search"] = str(search).strip()
        res = transport["call_db"]("projects", "list", payload)
        projects = res.get("projects", []) if isinstance(res, dict) else []
        count = res.get("count", len(projects)) if isinstance(res, dict) else len(projects)
        return {"count": int(count), "projects": projects}

    if action == "create_project":
        name = str(inputs.get("name") or "").strip()
        key = str(inputs.get("key") or "").strip()
        description = inputs.get("description")
        if description is not None:
            description = str(description).strip() or None
        if not name:
            return _err(400, "name is required")
        if not key:
            return _err(400, "key is required")
        # Validate unique key (case-insensitive) via list search
        try:
            existing = transport["call_db"]("projects", "list", {"search": key})
            for p in (existing.get("projects") or []):
                if str(p.get("key") or "").strip().lower() == key.lower():
                    return _err(409, "Project key already exists")
        except Exception:
            pass
        payload = {"key": key, "name": name}
        if description is not None:
            payload["description"] = description
        if actor_id:
            payload["created_by"] = actor_id
        res = transport["call_db"]("projects", "create", payload)
        project = res.get("project") if isinstance(res, dict) else res
        if not isinstance(project, dict):
            project = {}
        pid = project.get("id")
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "actor_id": actor_id,
                "action": "create",
                "entity_type": "project",
                "entity_id": str(pid) if pid else None,
                "project_id": str(pid) if pid else None,
                "old_values": {},
                "new_values": project,
            })
        except Exception:
            pass
        return {"project": project}

    return _err(400, "Unknown action")
