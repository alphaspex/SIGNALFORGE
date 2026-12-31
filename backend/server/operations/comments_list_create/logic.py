import hashlib


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _current_user(transport):
    cookies = transport.get("cookies") or {}
    headers = transport.get("headers") or {}
    token = None
    for name in ("sid", "session_token", "session", "token"):
        if cookies.get(name):
            token = cookies.get(name)
            break
    if not token:
        auth = headers.get("authorization") or headers.get("Authorization") or ""
        if auth.lower().startswith("bearer "):
            token = auth[7:].strip()
    if not token:
        return None
    token_hash = hashlib.sha256(str(token).encode()).hexdigest()
    try:
        sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": token_hash})
    except Exception:
        return None
    if not sess or not sess.get("found") or not sess.get("user_id"):
        # Fallback: token may already be stored hash
        try:
            sess = transport["call_db"]("sessions", "get_session_by_token_hash", {"token_hash": str(token)})
        except Exception:
            return None
        if not sess or not sess.get("found") or not sess.get("user_id"):
            return None
    try:
        user = transport["call_db"]("users", "get_user_by_id", {"id": sess["user_id"]})
    except Exception:
        return None
    if not user or not user.get("id"):
        return None
    return user


def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") or inputs.get("action")
    params = transport.get("params") or {}
    issue_id = inputs.get("issue_id") or params.get("issue_id")
    if not issue_id:
        return _err(400, "issue_id is required")
    user = _current_user(transport)
    if not user:
        return _err(401, "Authentication required")

    if action == "list":
        try:
            res = transport["call_db"]("comments", "list_comments", {"issue_id": str(issue_id)})
        except Exception as e:
            return _err(404, str(e) or "Issue not found")
        comments = res.get("comments", []) if isinstance(res, dict) else []
        count = res.get("count", len(comments)) if isinstance(res, dict) else len(comments)
        return {"comments": comments, "count": count}

    if action == "create":
        body = inputs.get("body")
        if body is None or not str(body).strip():
            return _err(400, "body is required")
        try:
            res = transport["call_db"]("comments", "create_comment", {
                "issue_id": str(issue_id),
                "body": str(body),
                "author_id": user.get("id"),
                "author_email": user.get("email"),
            })
        except Exception as e:
            msg = str(e)
            # FK violation on issue_id indicates missing issue
            if "foreign key" in msg.lower() or "violates" in msg.lower() or "not found" in msg.lower():
                return _err(404, "Issue not found")
            return _err(400, msg or "Failed to create comment")
        comment = res.get("comment", res) if isinstance(res, dict) else {}
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "entity_type": "comment",
                "entity_id": comment.get("id") if isinstance(comment, dict) else None,
                "actor_id": user.get("id"),
                "actor_email": user.get("email"),
                "action": "create_comment",
                "new_values": comment if isinstance(comment, dict) else {"body": str(body), "issue_id": str(issue_id)},
                "old_values": {},
                "summary": "Comment created on issue %s" % issue_id,
            })
        except Exception:
            pass
        return {"comment": comment}

    return _err(400, "Unknown action")
