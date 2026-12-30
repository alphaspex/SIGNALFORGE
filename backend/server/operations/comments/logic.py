def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def _int(v):
    try:
        return int(v)
    except Exception:
        return None

def _get(d, *keys):
    if not isinstance(d, dict):
        return None
    low = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k in low and low[k] not in (None, ""):
            return low[k]
    return None

def _walk(x, out, depth=0):
    if depth > 8:
        return
    if isinstance(x, dict):
        out.append(x)
        for v in x.values():
            _walk(v, out, depth + 1)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _walk(v, out, depth + 1)

def _principal(d):
    if not isinstance(d, dict):
        return None, None
    uid = _int(_get(d, "id", "user_id", "actor_id", "author_id"))
    email = _get(d, "email", "author_email", "actor_email", "user_email")
    return uid, (str(email) if email else None)

def _auth(inputs, transport):
    dicts = []
    _walk(inputs, dicts)
    _walk(transport, dicts)
    headers = transport.get("headers") if isinstance(transport, dict) else None
    cookies = transport.get("cookies") if isinstance(transport, dict) else None
    if not isinstance(headers, dict):
        headers = _get(inputs, "headers") if isinstance(_get(inputs, "headers"), dict) else {}
    if not isinstance(cookies, dict):
        cookies = _get(inputs, "cookies") if isinstance(_get(inputs, "cookies"), dict) else {}
    tokens = []
    bypass = False
    uid = email = None
    for d in dicts:
        v = _get(d, "bypass_auth")
        if v is True or v == 1 or (isinstance(v, str) and v.strip().lower() in ("1", "true", "yes")):
            bypass = True
        for k in ("user", "actor", "current_user", "auth_user", "session_user"):
            nv = _get(d, k)
            if isinstance(nv, dict):
                u, e = _principal(nv)
                if uid is None and u is not None:
                    uid, email = u, e
        # session dict may contain nested user; only use as principal if it has id/email directly
        sv = _get(d, "session")
        if isinstance(sv, dict):
            u, e = _principal(sv)
            if uid is None and u is not None:
                uid, email = u, e
            else:
                nv = _get(sv, "user", "actor")
                if isinstance(nv, dict) and uid is None:
                    uid, email = _principal(nv)
        for k in ("token", "session_cookie", "session_id", "sid", "access_token"):
            tv = _get(d, k)
            if isinstance(tv, str) and tv.strip():
                tokens.append(tv.strip())
        # 'session'/'cookie' as string token (not dict)
        for k in ("session", "cookie"):
            tv = _get(d, k)
            if isinstance(tv, str) and tv.strip():
                tokens.append(tv.strip())
            elif isinstance(tv, dict) and tv:
                for cv in tv.values():
                    if isinstance(cv, str) and cv.strip():
                        tokens.append(cv.strip())
        ah = _get(d, "authorization")
        if isinstance(ah, str) and ah.strip():
            tokens.append(ah.strip())
    if isinstance(cookies, dict):
        for cv in cookies.values():
            if isinstance(cv, str) and cv.strip():
                tokens.append(cv.strip())
    if isinstance(headers, dict):
        hlow = {str(k).lower(): v for k, v in headers.items()}
        for k in ("cookie", "authorization"):
            hv = hlow.get(k)
            if isinstance(hv, str) and hv.strip():
                tokens.append(hv.strip())
    # dedupe preserve order
    seen = set(); uniq = []
    for t in tokens:
        if t not in seen:
            seen.add(t); uniq.append(t)
    tokens = uniq
    if bypass:
        return True, uid, email
    call = transport.get("call_service") if isinstance(transport, dict) else None
    if tokens and callable(call):
        payloads = []
        pseen = set()
        def add(p):
            s = repr(sorted(p.items())) if isinstance(p, dict) else repr(p)
            if s not in pseen:
                pseen.add(s); payloads.append(p)
        for t in tokens:
            add({"token": t}); add({"cookie": t}); add({"session_cookie": t}); add({"session": t})
            add({"headers": headers or {}, "cookies": cookies or {}})
            add({"cookie": t, "headers": headers or {}, "cookies": cookies or {}})
            add({"token": t, "headers": headers or {}, "cookies": cookies or {}})
        if headers:
            add({"headers": headers})
        if cookies:
            add({"cookies": cookies})
        for p in payloads:
            try:
                res = call("operations/auth", "verify_session", p)
            except Exception:
                continue
            if not isinstance(res, dict):
                continue
            if _get(res, "valid") is True:
                u, e = _principal(res)
                if u is None:
                    for nk in ("user", "actor", "session"):
                        nv = _get(res, nk)
                        if isinstance(nv, dict):
                            u, e = _principal(nv); break
                return True, (u if u is not None else uid), (e or email)
        return False, uid, email
    if tokens and not callable(call):
        return False, uid, email
    # No credential: only internal injected principal (no token present) is trusted.
    if uid is not None:
        return True, uid, email
    return False, uid, email

def _issue_id(inputs, transport):
    v = _get(inputs, "issue_id")
    if v is None and isinstance(transport, dict):
        params = transport.get("params") or {}
        if isinstance(params, dict):
            v = params.get("issue_id")
    if v is None:
        # concrete path fallback /api/issues/<id>/comments
        for src in (transport, inputs):
            p = _get(src, "path", "url") if isinstance(src, dict) else None
            if isinstance(p, str) and "/issues/" in p:
                parts = p.strip("/").split("/")
                if "issues" in parts:
                    i = parts.index("issues")
                    if i + 1 < len(parts):
                        v = parts[i + 1]; break
    return _int(v) if v is not None else None

def handle(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    action = transport.get("action") or inputs.get("action") or inputs.get("_action")
    # normalize legacy names to locked names
    if action == "list_comments":
        action = "comments_list"
    elif action == "create_comment":
        action = "comments_create"
    ok, author_id, author_email = _auth(inputs, transport)
    if not ok:
        return _err(401, "authentication required")
    if action == "comments_list":
        issue_id = _issue_id(inputs, transport)
        if issue_id is None:
            return _err(400, "issue_id is required and must be an integer")
        try:
            res = transport["call_db"]("issue_comments", "list_comments_by_issue", {"issue_id": issue_id})
        except Exception as e:
            return _err(500, str(e) or "failed to list comments")
        comments = res.get("comments") if isinstance(res, dict) else res
        return {"comments": comments if isinstance(comments, list) else []}
    if action == "comments_create":
        issue_id = _issue_id(inputs, transport)
        if issue_id is None:
            return _err(400, "issue_id is required and must be an integer")
        body = inputs.get("body")
        if not isinstance(body, str) or not body.strip():
            return _err(400, "body is required and must be non-empty")
        body = body.strip()
        try:
            res = transport["call_db"]("issue_comments", "create_comment", {"issue_id": issue_id, "body": body, "author_id": author_id, "author_email": author_email})
        except Exception as e:
            return _err(500, str(e) or "failed to create comment")
        comment = res.get("comment") if isinstance(res, dict) and isinstance(res.get("comment"), dict) else res
        if not isinstance(comment, dict):
            comment = {"id": None, "issue_id": issue_id, "body": body, "author_id": author_id, "author_email": author_email, "created_at": None}
        try:
            transport["call_db"]("activity_log", "log_activity", {"action": "comment_created", "actor_id": author_id, "actor_email": author_email, "entity_type": "comment", "entity_id": _int(comment.get("id")), "issue_id": issue_id, "new_values": comment, "summary": body[:200]})
        except Exception:
            pass
        return comment
    return _err(400, "unknown action: %s" % action)
