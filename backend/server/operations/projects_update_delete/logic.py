def _actor(inputs, transport):
    for src in (inputs, transport.get("headers") or {}, transport.get("params") or {}):
        if isinstance(src, dict):
            for k in ("actor_id", "user_id", "x-user-id", "x-actor-id", "created_by"):
                v = src.get(k)
                if v:
                    return str(v)
    # headers may use different casing
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        for k, v in headers.items():
            if str(k).lower() in ("x-user-id", "x-actor-id", "user-id", "actor-id") and v:
                return str(v)
    return None


def _pid(inputs, transport):
    pid = inputs.get("id")
    if not pid:
        params = transport.get("params") or {}
        if isinstance(params, dict):
            pid = params.get("id")
    return str(pid) if pid else None


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _log(transport, action, actor, pid, old, new):
    try:
        transport["call_db"]("activity_log", "create_activity", {
            "action": action,
            "actor_id": actor,
            "entity_type": "project",
            "entity_id": pid,
            "project_id": pid,
            "old_values": old or {},
            "new_values": new or {},
            "details": f"Project {action}d: {pid}",
        })
    except Exception:
        pass


def _get_old(transport, pid):
    res = transport["call_db"]("projects", "get", {"id": pid})
    if isinstance(res, dict):
        return res.get("project") or res
    return res


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    pid = _pid(inputs, transport)
    if not pid:
        return _err(400, "id is required")
    actor = _actor(inputs, transport)

    if action == "update_project":
        try:
            old = _get_old(transport, pid)
        except Exception:
            return _err(404, "Project not found")
        payload = {"id": pid}
        for field in ("name", "key", "description", "archived"):
            if field in inputs and inputs[field] is not None:
                payload[field] = inputs[field]
        try:
            res = transport["call_db"]("projects", "update", payload)
        except Exception as e:
            return _err(400, str(e))
        project = res.get("project") if isinstance(res, dict) else res
        _log(transport, "update", actor, pid, old, project)
        return {"project": project}

    if action == "delete_project":
        try:
            old = _get_old(transport, pid)
        except Exception:
            return _err(404, "Project not found")
        try:
            res = transport["call_db"]("projects", "delete", {"id": pid})
        except Exception as e:
            return _err(400, str(e))
        success = res.get("success", True) if isinstance(res, dict) else True
        _log(transport, "delete", actor, pid, old, {})
        return {"id": pid, "success": bool(success)}

    return _err(400, f"Unknown action: {action}")
