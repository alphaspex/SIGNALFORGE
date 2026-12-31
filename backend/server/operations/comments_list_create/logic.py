def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _extract_token(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        auth = headers.get("authorization") or headers.get("Authorization") or ""
        if isinstance(auth, str) and auth.strip():
            auth = auth.strip()
            if auth.lower().startswith("bearer "):
                if auth[7:].strip():
                    return auth[7:].strip()
            else:
                return auth
        for k in ("token", "reg_token", "access_token", "x-token", "x-reg-token", "x-access-token", "x-auth-token"):
            if headers.get(k):
                return str(headers[k])
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("session", "token", "access_token", "JWT", "jwt", "session_token", "auth_token"):
            if cookies.get(k):
                return str(cookies[k])
    for src in (transport.get("query") or {}, inputs, transport.get("params") or {}, transport):
        if isinstance(src, dict):
            for k in ("token", "reg_token", "access_token"):
                if src.get(k):
                    return str(src[k])
    return None


def _actor_id(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    for src in (inputs, transport):
        if not isinstance(src, dict):
            continue
        for k in ("_actor_id", "actor_id", "user_id", "current_user_id", "author_id"):
            if src.get(k):
                return str(src[k])
        if src is transport and src.get("id"):
            return str(src["id"])
        for k in ("user", "current_user", "actor"):
            u = src.get(k)
            if isinstance(u, dict):
                v = u.get("id") or u.get("user_id") or u.get("_actor_id") or u.get("actor_id")
                if v:
                    return str(v)
            elif u:
                return str(u)
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        for k in ("x-user-id", "x-user_id", "x-current-user-id", "x-actor-id", "_actor_id"):
            if headers.get(k):
                return str(headers[k])
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("user_id", "actor_id", "_actor_id"):
            if cookies.get(k):
                return str(cookies[k])
    tok = _extract_token(inputs, transport)
    if tok:
        if "." not in tok:
            return tok
        try:
            import base64, json
            part = tok.split(".")[1]
            part += "=" * (-len(part) % 4)
            payload = json.loads(base64.urlsafe_b64decode(part.encode()))
            if isinstance(payload, dict):
                v = payload.get("id") or payload.get("user_id") or payload.get("_actor_id") or payload.get("actor_id") or payload.get("sub")
                if v:
                    return str(v)
        except Exception:
            pass
    return None


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    actor_id = _actor_id(inputs, transport)
    if not actor_id:
        return _err(401, "Authentication required")
    try:
        res = transport["call_db"]("users", "get_user_by_id", {"id": actor_id})
        if isinstance(res, dict) and "found" in res and not res.get("found"):
            return _err(401, "Authentication required")
    except Exception:
        pass
    issue_id = inputs.get("issue_id")
    if not issue_id and isinstance(transport.get("params"), dict):
        issue_id = transport["params"].get("issue_id")
    if not issue_id:
        return _err(400, "issue_id is required")
    issue_id = str(issue_id)
    try:
        res = transport["call_db"]("issues", "issues_get", {"id": issue_id})
    except Exception:
        return _err(404, "Issue not found")
    issue = res.get("issue", res) if isinstance(res, dict) else None
    if not isinstance(issue, dict) or not issue.get("id"):
        return _err(404, "Issue not found")
    if action == "comments_list":
        res = transport["call_db"]("comments", "list_comments", {"issue_id": issue_id, "limit?": None, "offset?": None})
        return {"comments": res.get("comments", []) if isinstance(res, dict) else []}
    if action == "comments_create":
        body = inputs.get("body")
        if not body or not str(body).strip():
            return _err(400, "body is required")
        res = transport["call_db"]("comments", "create_comment", {"author_id?": actor_id, "body": body, "issue_id": issue_id})
        comment = res.get("comment", res) if isinstance(res, dict) else {}
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "action": "comment_created",
                "actor_id": actor_id,
                "details": "Created comment",
                "entity_id": str(comment.get("id")) if isinstance(comment, dict) and comment.get("id") else None,
                "entity_type": "comment",
                "issue_id": issue_id,
                "new_values": comment if isinstance(comment, dict) else None,
                "old_values": None,
                "project_id": issue.get("project_id") or None,
            })
        except Exception:
            pass
        return {"comment": comment}
    return _err(400, "Unknown action")
