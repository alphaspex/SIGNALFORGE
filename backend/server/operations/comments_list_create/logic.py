def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _current_user_id(inputs, transport):
    for src in (inputs, transport):
        if not isinstance(src, dict):
            continue
        for k in ("user_id", "current_user_id", "author_id", "actor_id"):
            if src.get(k):
                return str(src[k])
        u = src.get("user") or src.get("current_user")
        if isinstance(u, dict):
            v = u.get("id") or u.get("user_id")
            if v:
                return str(v)
        elif u:
            return str(u)
    headers = transport.get("headers") or {}
    if isinstance(headers, dict):
        for k in ("x-user-id", "x-user_id", "x-current-user-id"):
            if headers.get(k):
                return str(headers[k])
    return None


def _issue_id(inputs, transport):
    v = inputs.get("issue_id")
    if not v and isinstance(transport.get("params"), dict):
        v = transport["params"].get("issue_id")
    return str(v) if v else None


def _get_issue(transport, issue_id):
    try:
        res = transport["call_db"]("issues", "issues_get", {"id": issue_id})
    except Exception:
        return None
    if not isinstance(res, dict):
        return None
    issue = res.get("issue", res)
    return issue if isinstance(issue, dict) and issue.get("id") else None


def _verify_user(transport, user_id):
    # Best-effort validation via db/users; only reject on explicit not-found.
    try:
        res = transport["call_db"]("users", "get_user_by_id", {"id": user_id})
        if isinstance(res, dict) and "found" in res and not res.get("found"):
            return False
    except Exception:
        pass
    return True


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action")
    user_id = _current_user_id(inputs, transport)
    if not user_id:
        return _err(401, "Authentication required")
    if not _verify_user(transport, user_id):
        return _err(401, "Authentication required")

    issue_id = _issue_id(inputs, transport)
    if not issue_id:
        return _err(400, "issue_id is required")

    issue = _get_issue(transport, issue_id)
    if not issue:
        return _err(404, "Issue not found")

    if action == "comments_list":
        res = transport["call_db"]("comments", "list_comments", {"issue_id": issue_id})
        comments = res.get("comments", []) if isinstance(res, dict) else []
        return {"comments": comments}

    if action == "comments_create":
        body = inputs.get("body")
        if not body or not str(body).strip():
            return _err(400, "body is required")
        res = transport["call_db"]("comments", "create_comment", {"author_id": user_id, "body": body, "issue_id": issue_id})
        comment = res.get("comment", res) if isinstance(res, dict) else {}
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "actor_id": user_id,
                "action": "create",
                "entity_type": "comment",
                "entity_id": str(comment.get("id")) if isinstance(comment, dict) and comment.get("id") else None,
                "issue_id": issue_id,
                "project_id": issue.get("project_id"),
                "new_values": comment if isinstance(comment, dict) else {},
                "details": "Created comment",
            })
        except Exception:
            pass
        return {"comment": comment}

    return _err(400, "Unknown action")
