import base64
import json

STATUSES = {"backlog", "in_progress", "review", "done"}
PRIORITIES = {"low", "medium", "high", "urgent"}
ACTOR_KEYS = ("_actor_id", "actor_id", "user_id", "_user_id", "current_user_id", "created_by")
TOKEN_KEYS = ("token", "reg_token", "access_token")


def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def _clean(v):
    if isinstance(v, str):
        v = v.strip()
        return v or None
    return v or None


def _extract_token(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    headers = transport.get("headers") if isinstance(transport.get("headers"), dict) else {}
    # headers: case-insensitive lookup
    lower = {str(k).lower(): v for k, v in headers.items()}
    auth = _clean(lower.get("authorization") or lower.get("x-authorization"))
    if auth:
        parts = str(auth).split(None, 1)
        if len(parts) == 2 and parts[0].lower() == "bearer":
            return parts[1].strip()
        return str(auth).strip()
    for k in ("x-auth-token", "x-access-token", "token", "reg_token", "access_token"):
        v = _clean(lower.get(k))
        if v:
            return str(v)
    # cookies dict
    cookies = transport.get("cookies") if isinstance(transport.get("cookies"), dict) else {}
    for k in ("session", "token", "access_token", "JWT", "jwt", "session_id", "sid"):
        v = _clean(cookies.get(k))
        if v:
            return str(v)
    # Cookie header string
    cookie_hdr = lower.get("cookie")
    if cookie_hdr:
        for part in str(cookie_hdr).split(";"):
            if "=" in part:
                k, v = part.split("=", 1)
                if k.strip() in ("session", "token", "access_token", "JWT", "jwt", "session_id", "sid"):
                    v = v.strip().strip('"')
                    if v:
                        return v
    # header/query/body token keys in inputs, transport query/params/headers/cookies
    sources = [inputs, transport.get("query"), transport.get("params"), transport.get("headers"), transport.get("cookies"), transport]
    for src in sources:
        if isinstance(src, dict):
            for k in TOKEN_KEYS:
                v = _clean(src.get(k))
                if v:
                    return str(v)
            # nested containers
            for nk in ("body", "data", "query", "params"):
                nested = src.get(nk)
                if isinstance(nested, dict):
                    for k in TOKEN_KEYS:
                        v = _clean(nested.get(k))
                        if v:
                            return str(v)
    # raw_body dict
    raw = transport.get("raw_body")
    if isinstance(raw, dict):
        for k in TOKEN_KEYS:
            v = _clean(raw.get(k))
            if v:
                return str(v)
    return None


def _jwt_actor(token):
    try:
        parts = str(token).split(".")
        if len(parts) != 3:
            return None
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        data = json.loads(base64.urlsafe_b64decode(payload.encode()).decode("utf-8", "ignore"))
        if isinstance(data, dict):
            for k in ("_actor_id", "actor_id", "user_id", "_user_id", "id", "sub"):
                if data.get(k):
                    return str(data[k])
    except Exception:
        pass
    return None


def _actor_id(inputs, transport):
    inputs = inputs if isinstance(inputs, dict) else {}
    transport = transport if isinstance(transport, dict) else {}
    for src in (inputs, transport):
        if isinstance(src, dict):
            for k in ACTOR_KEYS:
                v = _clean(src.get(k))
                if v:
                    return str(v)
            for nk in ("user", "current_user", "auth", "session", "_actor", "actor"):
                u = src.get(nk)
                if isinstance(u, dict):
                    for k in ACTOR_KEYS + ("id",):
                        if u.get(k):
                            return str(u[k])
                elif isinstance(u, str) and u.strip():
                    return u.strip()
    headers = transport.get("headers") if isinstance(transport.get("headers"), dict) else {}
    lower = {str(k).lower(): v for k, v in headers.items()}
    for k in ("x-user-id", "x-user_id", "_actor_id", "actor_id", "user_id"):
        if lower.get(k):
            return str(lower[k])
    token = _extract_token(inputs, transport)
    if token:
        return _jwt_actor(token) or str(token)
    return None


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport if isinstance(transport, dict) else {}
    action = transport.get("action")
    actor = _actor_id(inputs, transport)
    if not actor:
        return _err(401, "Authentication required")

    if action == "list_issues":
        status = inputs.get("status")
        priority = inputs.get("priority")
        if status is not None and status not in STATUSES:
            return _err(400, "Invalid status")
        if priority is not None and priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        payload = {
            "assignee_id": inputs.get("assignee_id"),
            "priority": inputs.get("priority"),
            "project_id": inputs.get("project_id"),
            "search": inputs.get("search"),
            "status": inputs.get("status"),
        }
        try:
            res = transport["call_db"]("issues", "issues_list", payload)
        except Exception as e:
            return _err(400, str(e))
        issues = res.get("issues", []) if isinstance(res, dict) else []
        count = res.get("count", len(issues)) if isinstance(res, dict) else len(issues)
        return {"count": count, "issues": issues}

    if action == "create_issue":
        title = inputs.get("title")
        if isinstance(title, str):
            title = title.strip()
        project_id = inputs.get("project_id")
        if not title:
            return _err(400, "title is required")
        if not project_id:
            return _err(400, "project_id is required")
        status = inputs.get("status")
        priority = inputs.get("priority")
        if status is not None and status not in STATUSES:
            return _err(400, "Invalid status")
        if priority is not None and priority not in PRIORITIES:
            return _err(400, "Invalid priority")
        try:
            proj = transport["call_db"]("projects", "get", {"id": project_id})
        except Exception:
            return _err(404, "Project not found")
        if not (isinstance(proj, dict) and proj.get("project")):
            return _err(404, "Project not found")
        payload = {
            "assignee_id": inputs.get("assignee_id"),
            "created_by": actor,
            "description": inputs.get("description"),
            "priority": priority,
            "project_id": project_id,
            "status": status,
            "title": title,
        }
        try:
            res = transport["call_db"]("issues", "issues_create", payload)
        except Exception as e:
            return _err(400, str(e))
        issue = res.get("issue") if isinstance(res, dict) else res
        if not isinstance(issue, dict):
            issue = {}
        issue_id = issue.get("id")
        try:
            transport["call_db"]("activity_log", "create_activity", {
                "action": "issue_created",
                "actor_id": actor,
                "details": None,
                "entity_id": issue_id,
                "entity_type": "issue",
                "issue_id": issue_id,
                "new_values": issue,
                "old_values": None,
                "project_id": project_id,
            })
        except Exception:
            pass
        return {"issue": issue}

    return _err(400, "Unknown action")
