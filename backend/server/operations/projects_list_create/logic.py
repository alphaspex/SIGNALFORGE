import base64, json

def _jwt_id(token):
    if not token or not isinstance(token, str):
        return None
    t = token.strip()
    if t.lower().startswith("bearer "):
        t = t[7:].strip()
    if "." in t:
        p = t.split(".")
        if len(p) >= 2:
            seg = p[1] + "=" * (-len(p[1]) % 4)
            try:
                d = json.loads(base64.urlsafe_b64decode(seg.encode()).decode("utf-8", "ignore"))
                if isinstance(d, dict):
                    for k in ("user_id", "sub", "uid", "actor_id", "id", "userId"):
                        if d.get(k):
                            return str(d[k])
                    u = d.get("user") or d.get("current_user")
                    if isinstance(u, dict) and u.get("id"):
                        return str(u["id"])
            except Exception:
                pass
        return None
    return t or None

def _from_cookie_str(s):
    if not isinstance(s, str) or "=" not in s:
        return None
    pairs = {}
    for part in s.split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            pairs[k.strip().lower()] = v.strip().strip('"')
    for k in ("token", "access_token", "reg_token", "auth_token", "jwt", "sid", "session", "session_id", "user_id", "uid", "actor_id"):
        if pairs.get(k):
            r = _jwt_id(pairs[k])
            if r:
                return r
    for v in pairs.values():
        if v and v.count(".") >= 2:
            r = _jwt_id(v)
            if r:
                return r
    return None

def _token_id(raw):
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    if "=" in s and ";" in s:
        return _from_cookie_str(s)
    return _jwt_id(s)

def _deep_id(obj, depth=0):
    if depth > 8 or obj is None:
        return None
    if isinstance(obj, dict):
        low = {str(k).lower(): k for k in obj.keys()}
        for lk in ("user_id", "current_user_id", "auth_user_id", "session_user_id", "actor_id", "principal_id", "identity_id", "uid", "sub", "_user_id", "x-user-id"):
            if lk in low and obj[low[lk]]:
                v = obj[low[lk]]
                if isinstance(v, dict) and v.get("id"):
                    return str(v["id"])
                if isinstance(v, (str, int)):
                    return str(v)
        for lk in ("token", "reg_token", "access_token", "auth_token", "jwt", "authorization"):
            if lk in low and obj[low[lk]]:
                r = _token_id(obj[low[lk]])
                if r:
                    return r
        for lk in ("user", "current_user", "auth_user", "session_user", "auth", "session", "identity", "principal", "actor", "claims", "jwt_claims", "token_payload"):
            if lk in low:
                v = obj[low[lk]]
                if isinstance(v, dict):
                    r = _deep_id(v, depth + 1)
                    if r:
                        return r
                    if v.get("id"):
                        return str(v["id"])
                elif isinstance(v, (str, int)) and v:
                    r = _jwt_id(str(v))
                    if r:
                        return r
        if ("email" in low or "username" in low) and "id" in low and obj.get(low["id"]):
            return str(obj[low["id"]])
        for v in obj.values():
            if isinstance(v, (dict, list)):
                r = _deep_id(v, depth + 1)
                if r:
                    return r
    elif isinstance(obj, list):
        for v in obj:
            r = _deep_id(v, depth + 1)
            if r:
                return r
    return None

def _extract_token(inputs, transport):
    # Returns raw token string from any form, case-insensitive headers
    if isinstance(transport, dict):
        headers = transport.get("headers") or {}
        if isinstance(headers, dict):
            hl = {str(k).lower(): v for k, v in headers.items()}
            for k in ("authorization", "x-auth-token", "x-access-token", "x-reg-token", "cookie"):
                if hl.get(k):
                    return str(hl[k])
        cookies = transport.get("cookies")
        if isinstance(cookies, dict):
            for k in ("token", "access_token", "reg_token", "auth_token", "jwt", "sid", "session", "session_id", "user_id", "uid", "actor_id", "id"):
                if cookies.get(k):
                    return str(cookies[k])
        elif isinstance(cookies, str) and cookies:
            return cookies
        for src in (transport.get("query") or {}, transport.get("params") or {}):
            if isinstance(src, dict):
                low = {str(k).lower(): v for k, v in src.items()}
                for k in ("token", "reg_token", "access_token", "auth_token", "jwt", "authorization"):
                    if low.get(k):
                        return str(low[k])
        for k in ("token", "reg_token", "access_token", "auth_token", "jwt", "authorization", "cookie"):
            if transport.get(k):
                return str(transport[k])
    if isinstance(inputs, dict):
        low = {str(k).lower(): v for k, v in inputs.items()}
        for k in ("token", "reg_token", "access_token", "auth_token", "jwt", "authorization"):
            if low.get(k):
                return str(low[k])
    return None

def _actor_id(inputs, transport):
    # Deep id first (covers user_id etc in inputs/transport)
    for src in (inputs, transport):
        if isinstance(src, dict):
            clean = {k: v for k, v in src.items() if not callable(v)}
            # exclude raw_body/callables handled; deep search params/query/headers/cookies too via transport itself
            r = _deep_id(clean)
            if r:
                return r
    if isinstance(transport, dict):
        headers = transport.get("headers") or {}
        if isinstance(headers, dict):
            hl = {str(k).lower(): v for k, v in headers.items()}
            for k in ("x-user-id", "x-auth-user-id", "x-current-user-id", "x-actor-id", "x-userid"):
                if hl.get(k):
                    return str(hl[k])
        cookies = transport.get("cookies") or {}
        if isinstance(cookies, dict):
            for v in cookies.values():
                if isinstance(v, str) and v:
                    r = _token_id(v)
                    if r:
                        return r
        rb = transport.get("raw_body")
        if isinstance(rb, (str, bytes)) and rb:
            try:
                parsed = json.loads(rb.decode() if isinstance(rb, bytes) else rb)
                r = _deep_id(parsed)
                if r:
                    return r
            except Exception:
                pass
    tok = _extract_token(inputs, transport)
    if tok:
        return _token_id(tok)
    return None

def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}

def handle(inputs, transport):
    inputs = inputs or {}
    actor_id = _actor_id(inputs, transport)
    if not actor_id:
        return _err(401, "Authentication required")
    action = transport.get("action") if isinstance(transport, dict) else None
    if action == "list_projects":
        search = inputs.get("search")
        if search is None and isinstance(transport, dict):
            search = (transport.get("query") or {}).get("search")
        payload = {"archived": None, "search": str(search).strip() if search else None}
        res = transport["call_db"]("projects", "list", payload) or {}
        projects = res.get("projects", []) if isinstance(res, dict) else []
        count = res.get("count", len(projects)) if isinstance(res, dict) else len(projects)
        return {"count": int(count), "projects": projects}
    if action == "create_project":
        name = str(inputs.get("name") or "").strip()
        key = str(inputs.get("key") or "").strip()
        description = inputs.get("description")
        if description is not None:
            description = str(description).strip() or None
        if not name:
            return _err(400, "name is required")
        if not key:
            return _err(400, "key is required")
        try:
            existing = transport["call_db"]("projects", "list", {"archived": None, "search": key}) or {}
            for p in (existing.get("projects") or []):
                if str(p.get("key") or "").strip().lower() == key.lower():
                    return _err(409, "Project key already exists")
        except Exception:
            pass
        payload = {"created_by": actor_id, "description": description if description is not None else None, "key": key, "name": name}
        try:
            res = transport["call_db"]("projects", "create", payload) or {}
        except Exception as e:
            msg = str(e).lower()
            if "unique" in msg or "duplicate" in msg or "already exists" in msg or "key" in msg:
                return _err(409, "Project key already exists")
            raise
        project = res.get("project") if isinstance(res, dict) else res
        if not isinstance(project, dict):
            project = {}
        pid = str(project["id"]) if project.get("id") else None
        try:
            transport["call_db"]("activity_log", "create_activity", {"actor_id": actor_id, "action": "project_created", "details": None, "entity_id": pid, "entity_type": "project", "issue_id": None, "new_values": project if project else None, "old_values": None, "project_id": pid})
        except Exception:
            pass
        return {"project": project}
    return _err(400, "Unknown action")
