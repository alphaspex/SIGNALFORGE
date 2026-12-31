import hashlib
from datetime import datetime, timezone


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _token(transport):
    cookies = transport.get("cookies") or {}
    for name in ("sid", "session_token", "session", "token", "auth_token", "session_id"):
        if cookies.get(name):
            return str(cookies[name])
    headers = transport.get("headers") or {}
    auth = headers.get("authorization") or headers.get("Authorization") or ""
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    raw = headers.get("cookie") or headers.get("Cookie") or ""
    for part in raw.split(";"):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            if k in ("sid", "session_token", "session", "token", "auth_token", "session_id"):
                return v.strip()
    return None


def _current_user(transport):
    token = _token(transport)
    if not token:
        return None, _err(401, "Authentication required")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    try:
        sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": token_hash})
    except Exception:
        return None, _err(401, "Invalid session")
    if not sess or not sess.get("found") or not sess.get("user_id"):
        return None, _err(401, "Invalid session")
    exp = sess.get("expires_at")
    if exp:
        try:
            exp_dt = datetime.fromisoformat(str(exp).replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            if exp_dt < datetime.now(timezone.utc):
                return None, _err(401, "Session expired")
        except Exception:
            pass
    try:
        user = transport["call_db"]("users", "get_user_by_id", {"id": sess["user_id"]})
    except Exception:
        return None, _err(401, "Invalid session")
    if not user or not user.get("id"):
        return None, _err(401, "Invalid session")
    return user, None


def _truthy(v):
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    return str(v).lower() in ("1", "true", "yes", "on")


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") or inputs.get("action")
    user, err = _current_user(transport)
    if err:
        return err

    if action == "list_projects":
        include = inputs.get("include_archived")
        if include is None:
            include = (transport.get("query") or {}).get("include_archived")
        payload = {} if _truthy(include) else {"archived": False}
        try:
            res = transport["call_db"]("projects", "list_projects", payload)
        except Exception as e:
            return _err(500, str(e))
        projects = (res or {}).get("projects") or []
        if not _truthy(include):
            projects = [p for p in projects if not p.get("archived")]
        return {"projects": projects, "count": len(projects)}

    if action == "create_project":
        key = str(inputs.get("key") or "").strip()
        name = str(inputs.get("name") or "").strip()
        description = inputs.get("description")
        if description is not None:
            description = str(description)
        if not key or not name:
            return _err(400, "key and name are required")
        def _norm_desc(v):
            return "" if v is None else str(v)
        def _find_exact():
            candidates = []
            for payload in ({"search": key}, {"owner_id": str(user["id"]), "search": key}, {}):
                try:
                    res = transport["call_db"]("projects", "list_projects", payload) or {}
                except Exception:
                    continue
                for p in res.get("projects") or []:
                    if p.get("key") == key and p not in candidates:
                        candidates.append(p)
                if candidates:
                    break
            return candidates[0] if candidates else None
        def _replay_or_conflict():
            p = _find_exact()
            if not p:
                return None
            if str(p.get("owner_id") or "") == str(user["id"]) and str(p.get("name") or "") == name and _norm_desc(p.get("description")) == _norm_desc(description):
                return {"project": p}
            return _err(409, "Project key already exists")
        replay = _replay_or_conflict()
        if replay is not None:
            return replay
        try:
            res = transport["call_db"]("projects", "create_project", {"key": key, "name": name, "description": description, "owner_id": user["id"]})
        except Exception as e:
            msg = str(e)
            low = msg.lower()
            if "unique" in low or "duplicate" in low or "already exists" in low or "409" in low or "conflict" in low:
                replay = _replay_or_conflict()
                if replay is not None:
                    return replay
                return _err(409, "Project key already exists")
            return _err(500, msg)
        project = (res or {}).get("project") or res or {}
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "entity_type": "project",
                "entity_id": project.get("id"),
                "actor_id": user.get("id"),
                "actor_email": user.get("email"),
                "action": "create",
                "old_values": {},
                "new_values": project,
                "summary": f"Created project {key} ({name})",
            })
        except Exception:
            pass
        return {"project": project}

    return _err(400, f"Unknown action: {action}")
