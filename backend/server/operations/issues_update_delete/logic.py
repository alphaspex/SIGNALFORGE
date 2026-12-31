def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _extract_token(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    # body / inputs token fields
    for src in (inputs, transport.get("raw_body") if isinstance(transport.get("raw_body"), dict) else {}):
        if isinstance(src, dict):
            for k in ("token", "reg_token", "access_token"):
                if src.get(k):
                    return str(src[k])
    # query token fields
    query = transport.get("query") or {}
    if isinstance(query, dict):
        for k in ("token", "reg_token", "access_token"):
            if query.get(k):
                return str(query[k])
    # headers: Authorization Bearer/raw, plus token headers
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        lower = {str(k).lower(): v for k, v in headers.items()}
        auth = lower.get("authorization")
        if auth:
            val = str(auth).strip()
            if val.lower().startswith("bearer "):
                val = val[7:].strip()
            if val:
                return val
        for k in ("token", "reg_token", "access_token", "x-token", "x-access-token", "x-auth-token"):
            if lower.get(k):
                val = str(lower[k]).strip()
                if val.lower().startswith("bearer "):
                    val = val[7:].strip()
                if val:
                    return val
        # cookie header fallback
        cookie_hdr = lower.get("cookie")
        if cookie_hdr:
            for part in str(cookie_hdr).split(";"):
                if "=" in part:
                    name, val = part.strip().split("=", 1)
                    if name.strip() in ("session", "token", "access_token", "JWT", "jwt"):
                        return val.strip()
    # cookies dict: session/token/access_token/JWT
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("session", "token", "access_token", "JWT", "jwt"):
            if cookies.get(k):
                return str(cookies[k])
    elif isinstance(cookies, str):
        for part in cookies.split(";"):
            if "=" in part:
                name, val = part.strip().split("=", 1)
                if name.strip() in ("session", "token", "access_token", "JWT", "jwt"):
                    return val.strip()
    return None


def _actor_id(inputs, transport):
    token = _extract_token(inputs, transport)
    if token:
        return token
    inputs = inputs or {}
    transport = transport or {}
    for src in (inputs, transport, transport.get("params") or {}, transport.get("query") or {}):
        if isinstance(src, dict):
            for k in ("_actor_id", "actor_id", "user_id", "current_user_id", "created_by", "id_user", "uid"):
                if src.get(k):
                    return str(src[k])
            for k in ("user", "auth", "session", "current_user", "_actor", "actor"):
                v = src.get(k)
                if isinstance(v, dict):
                    for kk in ("_actor_id", "id", "user_id", "actor_id", "uid"):
                        if v.get(kk):
                            return str(v[kk])
                elif v:
                    return str(v)
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        lower = {str(k).lower(): v for k, v in headers.items()}
        for k in ("x-actor-id", "x-user-id", "x-user", "user-id", "user_id", "actor-id", "actor_id", "_actor_id"):
            if lower.get(k):
                return str(lower[k])
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("_actor_id", "actor_id", "user_id", "uid", "session_user_id", "user"):
            if cookies.get(k):
                return str(cookies[k])
    return None


def _log(transport, action, actor, issue_id, project_id, old_values, new_values, details):
    try:
        transport["call_db"]("activity_log", "create_activity", {
            "action": action,
            "actor_id": actor if actor is not None else None,
            "details": details if details is not None else None,
            "entity_id": issue_id if issue_id is not None else None,
            "entity_type": "issue",
            "issue_id": issue_id if issue_id is not None else None,
            "new_values": new_values if new_values is not None else None,
            "old_values": old_values if old_values is not None else None,
            "project_id": project_id if project_id is not None else None,
        })
    except Exception:
        pass


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    params = transport.get("params") or {}
    actor = _actor_id(inputs, transport)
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
        fields = ["assignee_id", "description", "priority", "project_id", "status", "title"]
        payload = {"id": issue_id}
        new_values, old_values = {}, {}
        for f in fields:
            v = inputs.get(f)
            payload[f + "?"] = v if v is not None else None
            if v is not None:
                new_values[f] = v
                old_values[f] = old.get(f)
        try:
            res = transport["call_db"]("issues", "issues_update", payload)
        except Exception as e:
            return _err(400, str(e) or "update failed")
        issue = (res or {}).get("issue") or {}
        project_id = new_values.get("project_id") or old.get("project_id") or issue.get("project_id")
        _log(transport, "issue_updated", actor, issue_id, project_id, old_values, new_values, "Issue updated")
        return {"issue": issue}

    return _err(400, "unknown action")
