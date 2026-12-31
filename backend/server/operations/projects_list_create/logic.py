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
    actor_id = _actor_id(inputs, transport)
    if not actor_id:
        return _err(401, "Authentication required")
    action = transport.get("action") if isinstance(transport, dict) else None

    if action == "list_projects":
        search = inputs.get("search")
        if search is None and isinstance(transport, dict):
            search = (transport.get("query") or {}).get("search")
        payload = {}
        if search:
            payload["search"] = str(search).strip()
        res = transport["call_db"]("projects", "list", payload) or {}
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
        try:
            existing = transport["call_db"]("projects", "list", {"search": key}) or {}
            for p in (existing.get("projects") or []):
                if str(p.get("key") or "").strip().lower() == key.lower():
                    return _err(409, "Project key already exists")
        except Exception:
            pass
        payload = {"key": key, "name": name, "created_by": actor_id}
        if description is not None:
            payload["description"] = description
        try:
            res = transport["call_db"]("projects", "create", payload) or {}
        except Exception as e:
            msg = str(e).lower()
            if "unique" in msg or "duplicate" in msg or "already exists" in msg or "key" in msg:
                return _err(409, "Project key already exists")
            raise
        project = res.get("project") if isinstance(res, dict) else res
        if not isinstance(project, dict):
            project = {}
        pid = str(project["id"]) if project.get("id") else None
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "actor_id": actor_id,
                "action": "project_created",
                "entity_type": "project",
                "entity_id": pid,
                "project_id": pid,
                "old_values": {},
                "new_values": project,
            })
        except Exception:
            pass
        return {"project": project}

    return _err(400, "Unknown action")
