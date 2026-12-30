STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}
ALIASES = {"list_issues": "issues_list", "create_issue": "issues_create", "update_issue": "issues_update", "delete_issue": "issues_delete"}


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _int(v):
    try:
        return int(v) if v is not None and v != "" else None
    except Exception:
        return None


def _actor(inputs, transport):
    actor_id, actor_email = None, None
    for src in (inputs or {}, transport or {}):
        if not isinstance(src, dict):
            continue
        u = src.get("user") or src.get("actor") or src.get("session_user") or src.get("session")
        if isinstance(u, dict):
            actor_id = _int(u.get("id")) or actor_id
            actor_email = u.get("email") or actor_email
        for k in ("actor_id", "user_id", "created_by"):
            if _int(src.get(k)) is not None:
                actor_id = _int(src.get(k))
                break
        actor_email = actor_email or src.get("actor_email") or src.get("email")
        if actor_id is not None:
            break
    if actor_id is None and isinstance(transport, dict):
        h = transport.get("headers") or {}
        if isinstance(h, dict):
            actor_id = _int(h.get("x-user-id") or h.get("x-actor-id"))
            actor_email = actor_email or h.get("x-user-email")
    return actor_id, actor_email


def _credential(inputs, transport):
    # Mirror operations/projects: cookie/session_cookie/token/Authorization
    # from inputs/transport/headers/cookies.
    for src in (inputs or {}, transport or {}):
        if not isinstance(src, dict):
            continue
        for k in ("session_cookie", "session", "sid", "token", "access_token", "cookie", "authorization"):
            v = src.get(k)
            if isinstance(v, str) and v.strip():
                return v.strip()
            if isinstance(v, dict):
                for kk in ("session_cookie", "session", "sid", "token", "value"):
                    if isinstance(v.get(kk), str) and v.get(kk).strip():
                        return v.get(kk).strip()
        cookies = src.get("cookies")
        if isinstance(cookies, dict):
            for k in ("session_cookie", "session", "sid", "token", "access_token"):
                v = cookies.get(k)
                if isinstance(v, str) and v.strip():
                    return v.strip()
                if isinstance(v, dict) and isinstance(v.get("value"), str) and v.get("value").strip():
                    return v.get("value").strip()
        elif isinstance(cookies, list):
            for c in cookies:
                if isinstance(c, dict) and c.get("name") in ("session_cookie", "session", "sid", "token") and c.get("value"):
                    return str(c.get("value")).strip()
    for src in (transport or {}, inputs or {}):
        if not isinstance(src, dict):
            continue
        h = src.get("headers")
        if isinstance(h, dict):
            for k in ("authorization", "cookie", "x-session-cookie", "x-session", "x-token"):
                v = h.get(k)
                if isinstance(v, str) and v.strip():
                    v = v.strip()
                    if k == "cookie":
                        for part in v.split(";"):
                            if "=" in part:
                                name, val = part.strip().split("=", 1)
                                if name in ("session_cookie", "session", "sid", "token", "access_token") and val.strip():
                                    return val.strip()
                        continue
                    if v.lower().startswith("bearer "):
                        v = v[7:].strip()
                    if v:
                        return v
    return None


def _verify_auth(inputs, transport):
    cred = _credential(inputs, transport)
    if not cred:
        return _err(401, "unauthenticated")
    if cred.lower().startswith("bearer "):
        cred = cred[7:].strip()
    try:
        res = transport["call_service"]("operations/auth", "verify_session", {"session_cookie": cred, "token": cred, "cookie": cred, "session": cred})
    except Exception:
        return _err(401, "unauthenticated")
    if not isinstance(res, dict) or res.get("valid") is not True:
        return _err(401, "unauthenticated")
    user = res.get("user") or res.get("session_user") or res.get("actor")
    if isinstance(user, dict) and isinstance(inputs, dict) and not inputs.get("user"):
        inputs["user"] = user
    return None


def _validate(status, priority):
    if status is not None and status not in STATUSES:
        return _err(400, "invalid status")
    if priority is not None and priority not in PRIORITIES:
        return _err(400, "invalid priority")
    return None


def _clean(d):
    return {k: v for k, v in d.items() if v is not None}


def _log(transport, inputs, action, entity_id, project_id, old=None, new=None, summary=None):
    actor_id, actor_email = _actor(inputs, transport)
    payload = {"action": action, "actor_id": actor_id, "actor_email": actor_email,
               "entity_id": entity_id, "entity_type": "issue", "issue_id": entity_id,
               "project_id": project_id, "summary": summary}
    if old is not None:
        payload["old_values"] = old
    if new is not None:
        payload["new_values"] = new
    try:
        transport["call_db"]("activity_log", "log_activity", payload)
    except Exception:
        pass


def _get_old(transport, issue_id):
    res = transport["call_db"]("issues", "get_issue", {"id": issue_id})
    return (res or {}).get("issue", {}) or {}


def handle(inputs, transport):
    transport = transport or {}
    merged = {}
    for src in (transport.get("query"), transport.get("params"), inputs):
        if isinstance(src, dict):
            merged.update(src)
    inputs = merged
    action = ALIASES.get(transport.get("action"), transport.get("action"))
    if action not in ("issues_list", "issues_create", "issues_update", "issues_delete"):
        m = (transport.get("method") or "").upper()
        action = {"GET": "issues_list", "POST": "issues_create", "PATCH": "issues_update", "PUT": "issues_update", "DELETE": "issues_delete"}.get(m, action)
    auth_err = _verify_auth(inputs, transport)
    if auth_err:
        return auth_err

    if action == "issues_list":
        bad = _validate(inputs.get("status"), inputs.get("priority"))
        if bad:
            return bad
        payload = _clean({"assignee_user_id": _int(inputs.get("assignee_user_id")), "priority": inputs.get("priority"),
                          "project_id": _int(inputs.get("project_id")), "search": inputs.get("search"), "status": inputs.get("status")})
        res = transport["call_db"]("issues", "list_issues", payload) or {}
        issues = res.get("issues", [])
        return {"issues": issues, "count": res.get("count", len(issues))}

    if action == "issues_create":
        status = inputs.get("status") or "backlog"
        priority = inputs.get("priority") or "medium"
        bad = _validate(status, priority)
        if bad:
            return bad
        if not inputs.get("title") or _int(inputs.get("project_id")) is None:
            return _err(400, "title and project_id required")
        actor_id, _ = _actor(inputs, transport)
        payload = _clean({"assignee": inputs.get("assignee"), "assignee_user_id": _int(inputs.get("assignee_user_id")),
                          "created_by": actor_id, "description": inputs.get("description"), "priority": priority,
                          "project_id": _int(inputs.get("project_id")), "status": status, "title": inputs.get("title")})
        res = transport["call_db"]("issues", "create_issue", payload) or {}
        issue = res.get("issue", {}) or {}
        issue_id = issue.get("id") or res.get("id")
        _log(transport, inputs, "issue_created", issue_id, payload["project_id"], new=issue, summary=f"Issue created: {inputs.get('title')}")
        return {"issue": issue, "id": issue_id}

    if action == "issues_update":
        bad = _validate(inputs.get("status"), inputs.get("priority"))
        if bad:
            return bad
        issue_id = _int(inputs.get("id"))
        if issue_id is None:
            return _err(400, "id required")
        try:
            old = _get_old(transport, issue_id)
        except Exception:
            return _err(404, "issue not found")
        payload = _clean({"assignee": inputs.get("assignee"), "assignee_user_id": _int(inputs.get("assignee_user_id")),
                          "description": inputs.get("description"), "id": issue_id, "priority": inputs.get("priority"),
                          "status": inputs.get("status"), "title": inputs.get("title")})
        res = transport["call_db"]("issues", "update_issue", payload) or {}
        issue = res.get("issue", {}) or {}
        project_id = issue.get("project_id") or old.get("project_id")
        _log(transport, inputs, "issue_updated", issue_id, project_id,
             old=old, new=issue, summary=f"Issue updated: {issue.get('title') or old.get('title') or issue_id}")
        new_status = issue.get("status") or inputs.get("status")
        if new_status and old.get("status") and new_status != old.get("status"):
            _log(transport, inputs, "issue_moved", issue_id, project_id,
                 old=old, new=issue, summary=f"Issue moved: {old.get('status')} -> {new_status}")
        return {"issue": issue}

    if action == "issues_delete":
        issue_id = _int(inputs.get("id"))
        if issue_id is None:
            return _err(400, "id required")
        try:
            old = _get_old(transport, issue_id)
        except Exception:
            return _err(404, "issue not found")
        res = transport["call_db"]("issues", "delete_issue", {"id": issue_id}) or {}
        success = bool(res.get("success", True))
        _log(transport, inputs, "issue_deleted", issue_id, old.get("project_id"), old=old, summary=f"Issue deleted: {old.get('title') or issue_id}")
        return {"id": issue_id, "success": success}

    return _err(400, f"unknown action: {action}")
