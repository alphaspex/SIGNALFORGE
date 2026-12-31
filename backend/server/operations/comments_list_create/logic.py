def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _actor_id(inputs, transport):
    for src in (inputs, transport):
        if not isinstance(src, dict):
            continue
        for k in ("_actor_id", "actor_id", "user_id", "current_user_id", "author_id", "id"):
            # 'id' only trusted in transport context, not inputs (issue_id ambiguity handled by caller order)
            if src is inputs and k == "id":
                continue
            if src.get(k):
                return str(src[k])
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
        auth = headers.get("authorization") or headers.get("Authorization") or ""
        if isinstance(auth, str) and auth.lower().startswith("bearer "):
            tok = auth[7:].strip()
            # Only use token as id if it looks like a plain id (no dots); bridge normally injects _actor_id
            if tok and "." not in tok:
                return tok
    cookies = transport.get("cookies") or {}
    if isinstance(cookies, dict):
        for k in ("user_id", "actor_id", "_actor_id"):
            if cookies.get(k):
                return str(cookies[k])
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
