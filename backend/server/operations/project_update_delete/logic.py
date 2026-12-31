import hashlib

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _auth(transport):
    cookies = transport.get("cookies") or {}
    token = cookies.get("sid") or cookies.get("session") or cookies.get("token")
    if not token:
        headers = transport.get("headers") or {}
        raw = headers.get("cookie", "")
        for part in raw.split(";"):
            part = part.strip()
            if part.startswith("sid="):
                token = part[4:]
                break
    if not token:
        return None
    hashed = hashlib.sha256(token.encode()).hexdigest()
    for candidate in (hashed, token):
        try:
            sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": candidate})
        except Exception:
            continue
        if sess and sess.get("found") and sess.get("user_id"):
            try:
                user = transport["call_db"]("users", "get_user_by_id", {"id": sess["user_id"]})
            except Exception:
                return None
            if user and user.get("id"):
                return user
    return None

def _log(transport, user, action, entity_id, old, new, summary):
    try:
        transport["call_db"]("activity_log", "create_activity", {
            "action": action,
            "actor_id": user.get("id"),
            "actor_email": user.get("email"),
            "entity_type": "project",
            "entity_id": entity_id,
            "old_values": old or {},
            "new_values": new or {},
            "summary": summary,
        })
    except Exception:
        pass

def handle(inputs, transport):
    data = {}
    for src in (transport.get("params") or {}, transport.get("query") or {}, inputs or {}):
        if isinstance(src, dict):
            data.update(src)
    action = transport.get("action")
    user = _auth(transport)
    if not user:
        return _err(401, "unauthorized")
    pid = data.get("id")
    if not pid:
        return _err(400, "id required")
    old = {}
    try:
        got = transport["call_db"]("projects", "get_project", {"id": pid})
        old = (got or {}).get("project") or {}
    except Exception:
        if action == "update_project":
            return _err(404, "project not found")
        old = {}
    if action == "update_project":
        payload = {"id": pid}
        for k in ("key", "name", "description", "archived"):
            if k in data and data[k] is not None:
                payload[k] = data[k]
        try:
            res = transport["call_db"]("projects", "update_project", payload)
        except Exception as e:
            return _err(400, str(e))
        project = (res or {}).get("project") or {}
        _log(transport, user, "update", pid, old, project, "Project updated")
        return {"project": project}
    if action == "delete_project":
        try:
            res = transport["call_db"]("projects", "delete_project", {"id": pid})
        except Exception as e:
            return _err(400, str(e))
        ok = bool((res or {}).get("success", True))
        _log(transport, user, "delete", pid, old, {}, "Project deleted")
        return {"ok": ok, "success": ok}
    return _err(400, "unknown action")
