def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _int(v):
    try:
        return int(v)
    except Exception:
        return None


def _actor(inputs, transport):
    actor = {}
    for src in (transport, inputs):
        if isinstance(src, dict):
            for k in ("actor", "user", "session_user", "current_user", "auth_user", "auth", "session", "session_data"):
                if isinstance(src.get(k), dict):
                    actor = src[k]
                    break
        if actor:
            break
    aid = actor.get("id", actor.get("user_id", actor.get("actor_id")))
    email = actor.get("email", actor.get("author_email", actor.get("actor_email")))
    if aid is None and isinstance(transport, dict):
        aid = transport.get("user_id") or transport.get("actor_id")
    if not email and isinstance(transport, dict):
        email = transport.get("user_email") or transport.get("actor_email")
    if aid is None and isinstance(inputs, dict):
        aid = inputs.get("author_id") or inputs.get("actor_id")
    if not email and isinstance(inputs, dict):
        email = inputs.get("author_email") or inputs.get("actor_email")
    return _int(aid) if aid is not None else None, (str(email) if email else None)


def _issue_id(inputs, transport):
    v = inputs.get("issue_id") if isinstance(inputs, dict) else None
    if v is None and isinstance(transport, dict):
        params = transport.get("params") or {}
        if isinstance(params, dict):
            v = params.get("issue_id")
    return _int(v) if v is not None else None


def handle(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    action = transport.get("action") or inputs.get("action") or inputs.get("_action")
    author_id, author_email = _actor(inputs, transport)
    if author_id is None and not author_email:
        return _err(401, "authentication required")

    if action == "list_comments":
        issue_id = _issue_id(inputs, transport)
        if issue_id is None:
            return _err(400, "issue_id is required and must be an integer")
        try:
            res = transport["call_db"]("issue_comments", "list_comments_by_issue", {"issue_id": issue_id})
        except Exception as e:
            return _err(500, str(e) or "failed to list comments")
        comments = res.get("comments") if isinstance(res, dict) else res
        if not isinstance(comments, list):
            comments = []
        return {"comments": comments, "count": len(comments)}

    if action == "create_comment":
        issue_id = _issue_id(inputs, transport)
        if issue_id is None:
            return _err(400, "issue_id is required and must be an integer")
        body = inputs.get("body")
        if not isinstance(body, str) or not body.strip():
            return _err(400, "body is required and must be non-empty")
        body = body.strip()
        try:
            res = transport["call_db"]("issue_comments", "create_comment", {
                "issue_id": issue_id, "body": body,
                "author_id": author_id, "author_email": author_email,
            })
        except Exception as e:
            return _err(500, str(e) or "failed to create comment")
        if isinstance(res, dict) and isinstance(res.get("comment"), dict):
            comment = res["comment"]
        elif isinstance(res, dict):
            comment = res
        else:
            comment = {"id": None, "issue_id": issue_id, "body": body, "author_id": author_id, "author_email": author_email}
        try:
            transport["call_db"]("activity_log", "log_activity", {
                "action": "comment_created",
                "actor_id": author_id, "actor_email": author_email,
                "entity_type": "comment", "entity_id": _int(comment.get("id")),
                "issue_id": issue_id, "new_values": comment,
                "summary": body[:200],
            })
        except Exception:
            pass
        return {"comment": comment}

    return _err(400, "unknown action: %s" % action)
