def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _norm(k):
    return str(k).lower().lstrip("_").replace("-", "_")


def _actor_id(inputs, transport):
    keys = {"actor_id", "user_id", "x_user_id", "x_actor_id", "created_by", "current_user_id", "auth_user_id", "uid", "sub"}
    sources = [inputs, transport.get("headers") or {}, transport.get("cookies") or {}, transport.get("params") or {}, transport.get("query") or {}, transport]
    for src in sources:
        if not isinstance(src, dict):
            continue
        for k, v in src.items():
            if _norm(k) in keys and v:
                if isinstance(v, dict):
                    v = v.get("id") or v.get("user_id") or v.get("actor_id")
                if v:
                    return str(v)
        for k, v in src.items():
            if isinstance(v, dict) and _norm(k) in {"user", "actor", "current_user", "auth_user"}:
                for kk in ("id", "user_id", "actor_id"):
                    if v.get(kk):
                        return str(v[kk])
    # Last-resort: Authorization Bearer / token cookies (bridge may propagate session there)
    headers = transport.get("headers") or {}
    for k, v in headers.items():
        if _norm(k) == "authorization" and v:
            token = str(v)
            if token.lower().startswith("bearer "):
                token = token[7:].strip()
            if token:
                return token
    cookies = transport.get("cookies") or {}
    for k, v in cookies.items():
        if _norm(k) in {"sid", "session_id", "token", "access_token", "auth_token"} and v:
            return str(v)
    return None


def _pid(inputs, transport):
    pid = inputs.get("id")
    if not pid:
        params = transport.get("params") or {}
        if isinstance(params, dict):
            pid = params.get("id")
    return str(pid) if pid else None


def _log(transport, action, actor, pid, old, new):
    try:
        transport["call_db"]("activity_log", "create_activity", {
            "action": action,
            "actor_id": actor,
            "details": f"Project {action}: {pid}",
            "entity_id": pid,
            "entity_type": "project",
            "issue_id": None,
            "new_values": new or {},
            "old_values": old or {},
            "project_id": pid,
        })
    except Exception:
        pass


def _get_old(transport, pid):
    res = transport["call_db"]("projects", "get", {"id": pid})
    project = res.get("project") if isinstance(res, dict) else res
    if not project:
        raise LookupError("Project not found")
    return project


def _is_conflict(e):
    s = str(e).lower()
    return any(x in s for x in ("unique", "duplicate", "conflict", "already exists", "23505"))


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    actor = _actor_id(inputs, transport)
    if not actor:
        return _err(401, "Unauthorized")
    pid = _pid(inputs, transport)
    if not pid:
        return _err(400, "id is required")
    if action == "update_project":
        try:
            old = _get_old(transport, pid)
        except Exception:
            return _err(404, "Project not found")
        payload = {
            "id": pid,
            "archived": inputs.get("archived"),
            "description": inputs.get("description"),
            "key": inputs.get("key"),
            "name": inputs.get("name"),
        }
        try:
            res = transport["call_db"]("projects", "update", payload)
        except Exception as e:
            return _err(409, str(e)) if _is_conflict(e) else _err(400, str(e))
        project = res.get("project") if isinstance(res, dict) else res
        _log(transport, "project_updated", actor, pid, old, project)
        return {"project": project}
    if action == "delete_project":
        try:
            old = _get_old(transport, pid)
        except Exception:
            return _err(404, "Project not found")
        try:
            res = transport["call_db"]("projects", "delete", {"id": pid})
        except Exception as e:
            return _err(409, str(e)) if _is_conflict(e) else _err(400, str(e))
        success = res.get("success", True) if isinstance(res, dict) else True
        _log(transport, "project_deleted", actor, pid, old, {})
        return {"id": pid, "success": bool(success)}
    return _err(400, f"Unknown action: {action}")
