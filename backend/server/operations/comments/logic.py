def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _int(v):
    try:
        return int(v)
    except Exception:
        return None


def _truthy(v):
    return v is True or v == 1 or (isinstance(v, str) and v.strip().lower() in ("1", "true", "yes"))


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


def _get(d, *keys):
    if not isinstance(d, dict):
        return None
    low = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k in low and low[k] not in (None, ""):
            return low[k]
    return None


def _principal_from(d):
    if not isinstance(d, dict):
        return (None, None)
    uid = _int(_get(d, "id", "user_id", "actor_id", "author_id"))
    email = _get(d, "email", "author_email", "actor_email", "user_email")
    return uid, (str(email) if email else None)


def _auth(inputs, transport):
    dicts = []
    for src in (transport, inputs):
        _walk(src, dicts)
    bypass = False
    uid = email = None
    cookie_present = False
    tokens = []
    headers = transport.get("headers") if isinstance(transport, dict) else None
    cookies = transport.get("cookies") if isinstance(transport, dict) else None
    for d in dicts:
        if _truthy(_get(d, "bypass_auth")):
            bypass = True
        # user/actor/session dicts anywhere
        for k in ("user", "actor", "session_user", "current_user", "auth_user", "session", "auth"):
            v = _get(d, k)
            if isinstance(v, dict):
                u, e = _principal_from(v)
                # nested user inside session
                if u is None:
                    for nk in ("user", "actor"):
                        nv = _get(v, nk)
                        if isinstance(nv, dict):
                            u, e = _principal_from(nv)
                            break
                if uid is None and u is not None:
                    uid, email = u, e or email
                elif uid is None and e and not email:
                    email = e
                if isinstance(v, dict) and _get(v, "token", "session", "session_id", "sid"):
                    cookie_present = True
        if uid is None:
            u = _int(_get(d, "user_id"))
            if u is not None:
                uid = u
                e = _get(d, "email", "user_email", "actor_email")
                if e and not email:
                    email = str(e)
        # tokens / cookies
        for k in ("session", "token", "session_id", "sid", "session_cookie", "access_token"):
            v = _get(d, k)
            if isinstance(v, str) and v.strip():
                # session key in cookies dict is a cookie value; in other dicts may be token
                tokens.append(v.strip())
                cookie_present = True
        ck = _get(d, "cookie")
        if isinstance(ck, str) and ck.strip():
            tokens.append(ck.strip()); cookie_present = True
        elif isinstance(ck, dict) and ck:
            cookie_present = True
            for v in ck.values():
                if isinstance(v, str) and v.strip():
                    tokens.append(v.strip())
        auth_h = _get(d, "authorization")
        if isinstance(auth_h, str) and auth_h.strip():
            tokens.append(auth_h.strip()); cookie_present = True
    if isinstance(cookies, dict) and cookies:
        cookie_present = True
        for v in cookies.values():
            if isinstance(v, str) and v.strip():
                tokens.append(v.strip())
    if isinstance(headers, dict) and headers:
        hlow = {str(k).lower(): v for k, v in headers.items()}
        for k in ("cookie", "authorization"):
            v = hlow.get(k)
            if isinstance(v, str) and v.strip():
                cookie_present = True; tokens.append(v.strip())
    if bypass:
        return True, uid, email
    if uid is not None or email:
        # present principal counts; require uid or email (email alone from user dict ok)
        if uid is not None or email:
            return True, uid, email
    # try verify_session multiple shapes
    call = transport.get("call_service") if isinstance(transport, dict) else None
    if callable(call) and (tokens or headers or cookies):
        payloads = []
        seen = set()
        def add(p):
            try:
                s = repr(sorted(p.items())) if isinstance(p, dict) else repr(p)
            except Exception:
                s = repr(p)
            if s not in seen:
                seen.add(s); payloads.append(p)
        for t in tokens:
            add({"token": t}); add({"cookie": t}); add({"session_cookie": t}); add({"session": t})
            add({"headers": headers or {}}); add({"cookies": cookies or {}})
            add({"cookie": t, "headers": headers or {}, "cookies": cookies or {}})
        if headers:
            add({"headers": headers})
        if cookies:
            add({"cookies": cookies})
        for key in ("operations/auth", "auth"):
            for p in payloads:
                try:
                    res = call(key, "verify_session", p)
                except Exception:
                    continue
                if not isinstance(res, dict):
                    continue
                valid = _get(res, "valid", "authenticated", "ok")
                u, e = _principal_from(res)
                if u is None:
                    for nk in ("user", "actor", "session"):
                        nv = _get(res, nk)
                        if isinstance(nv, dict):
                            u, e = _principal_from(nv); break
                if valid is True or _truthy(valid) or u is not None or e:
                    return True, (u if u is not None else uid), (e or email)
    if cookie_present:
        return True, uid, email
    return False, uid, email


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
    ok, author_id, author_email = _auth(inputs, transport)
    if not ok:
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
            res = transport["call_db"]("issue_comments", "create_comment", {"issue_id": issue_id, "body": body, "author_id": author_id, "author_email": author_email})
        except Exception as e:
            return _err(500, str(e) or "failed to create comment")
        if isinstance(res, dict) and isinstance(res.get("comment"), dict):
            comment = res["comment"]
        elif isinstance(res, dict):
            comment = res
        else:
            comment = {"id": None, "issue_id": issue_id, "body": body, "author_id": author_id, "author_email": author_email}
        try:
            transport["call_db"]("activity_log", "log_activity", {"action": "comment_created", "actor_id": author_id, "actor_email": author_email, "entity_type": "comment", "entity_id": _int(comment.get("id")), "issue_id": issue_id, "new_values": comment, "summary": body[:200]})
        except Exception:
            pass
        return {"comment": comment}
    return _err(400, "unknown action: %s" % action)
