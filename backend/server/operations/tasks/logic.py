import hashlib
import re
from datetime import datetime, timezone

STATUSES = {"todo", "doing", "done"}

def _now_iso():
    return datetime.now(timezone.utc).isoformat()

def _parse_dt(v):
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None

def _err(status, msg):
    return {"error": msg, "_response": {"status": status, "body": {"error": msg}}}

def _ok(status, data):
    out = dict(data)
    out["_response"] = {"status": status, "body": dict(data)}
    return out

def _to_int(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v) if v.is_integer() else None
    s = str(v).strip()
    if not s:
        return None
    try:
        return int(s)
    except Exception:
        return None

def _strip_bearer(s):
    s = str(s).strip()
    if s.lower().startswith("bearer "):
        return s[7:].strip()
    if s.lower() == "bearer":
        return ""
    return s

def _ci_get(d, wanted):
    if not isinstance(d, dict):
        return None
    for k, v in d.items():
        if isinstance(k, str) and k.lower() == wanted and v:
            return v
    return None

def _get_token(inputs, transport):
    sources = []
    if isinstance(inputs, dict):
        sources.append(inputs)
        for k in ("headers", "_headers", "request", "meta"):
            pass
            # direct + case-insensitive nested containers
            for kk, vv in inputs.items():
                if isinstance(kk, str) and kk.lower() == k and isinstance(vv, dict):
                    sources.append(vv)
    if isinstance(transport, dict):
        sources.append(transport)
        for k in ("headers", "_headers", "request", "meta"):
            for kk, vv in transport.items():
                if isinstance(kk, str) and kk.lower() == k and isinstance(vv, dict):
                    sources.append(vv)
    # 1) Authorization case-insensitive in any source, plus nested headers dicts
    expanded = []
    for src in sources:
        expanded.append(src)
        if isinstance(src, dict):
            for kk, vv in src.items():
                if isinstance(kk, str) and kk.lower() in ("headers", "_headers") and isinstance(vv, dict):
                    expanded.append(vv)
    for src in expanded:
        val = _ci_get(src, "authorization")
        if val:
            tok = _strip_bearer(val)
            if tok:
                return tok
    # 2) token/access_token/auth_token fallbacks case-insensitive (strip Bearer if present)
    for src in expanded:
        for key in ("token", "access_token", "auth_token"):
            val = _ci_get(src, key)
            if val:
                tok = _strip_bearer(val)
                if tok:
                    return tok
    return None

def _unwrap(result, *keys):
    if result is None:
        return None
    if isinstance(result, dict):
        for k in keys:
            if k in result and result[k] is not None:
                return result[k]
        # if dict looks like a row itself (has id)
        if "id" in result:
            return result
        return result
    return result

def _is_member_result(result):
    if isinstance(result, bool):
        return result
    if isinstance(result, dict):
        for k in ("is_member", "member", "result", "ok", "exists"):
            if k in result:
                v = result[k]
                if isinstance(v, bool):
                    # ok alone ambiguous if also is_member present handled first; if only ok, treat as member flag only if no other keys?
                    if k == "ok" and "is_member" not in result and "result" not in result:
                        # many db impls return {ok:true, is_member:...}; if is_member absent, ok may just mean success
                        # check other keys
                        continue
                    return v
                if isinstance(v, (int, float)):
                    return bool(v)
        if "is_member" in result:
            return bool(result["is_member"])
        return False
    return bool(result)

def _call_db(call_db, table, action, payload):
    primary = table[3:] if isinstance(table, str) and table.startswith("db/") else table
    alternate = "db/" + primary if isinstance(primary, str) else primary
    try:
        return call_db(primary, action, payload)
    except TypeError:
        return call_db(alternate, action, payload)
    except RuntimeError as e:
        if "is not loaded" in str(e):
            return call_db(alternate, action, payload)
        raise
    except Exception as e:
        if "is not loaded" in str(e):
            return call_db(alternate, action, payload)
        raise

def _auth(inputs, transport, call_db):
    token = _get_token(inputs, transport)
    if not token:
        return None, None, _err(401, "unauthorized")
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    try:
        res = _call_db(call_db, "sessions", "get_by_token_hash", {"token_hash": token_hash})
    except Exception:
        return None, None, _err(401, "unauthorized")
    session = _unwrap(res, "session", "item", "row")
    if not session or not isinstance(session, dict):
        return None, None, _err(401, "unauthorized")
    exp = _parse_dt(session.get("expires_at"))
    now = datetime.now(timezone.utc)
    if exp is None or exp <= now:
        return None, None, _err(401, "unauthorized")
    user_id = session.get("user_id")
    if user_id is None:
        return None, None, _err(401, "unauthorized")
    try:
        ures = _call_db(call_db, "users", "get_by_id", {"id": user_id})
    except Exception:
        return None, None, _err(401, "unauthorized")
    user = _unwrap(ures, "user", "item", "row")
    if not user or not isinstance(user, dict) or user.get("id") is None:
        return None, None, _err(401, "unauthorized")
    return user, session, None

def _authorized(call_db, user, project_id):
    if user.get("role") == "admin":
        return True
    try:
        res = _call_db(call_db, "memberships", "is_member", {"user_id": user.get("id"), "project_id": project_id})
    except Exception:
        return False
    return _is_member_result(res)

def _project_id_from(inputs):
    if not isinstance(inputs, dict):
        return None, False
    for k in ("project_id", "id"):
        if inputs.get(k) is not None:
            v = _to_int(inputs.get(k))
            return v, v is not None
    # path params
    for container_key in ("params", "path_params", "route_params"):
        c = inputs.get(container_key)
        if isinstance(c, dict):
            for k in ("project_id", "id", "projectId"):
                if c.get(k) is not None:
                    v = _to_int(c.get(k))
                    return v, v is not None
    # path string like /api/projects/123/tasks
    path = inputs.get("path") or inputs.get("route") or inputs.get("url") or ""
    m = re.search(r"/projects/(\d+)", str(path))
    if m:
        return int(m.group(1)), True
    return None, False

def _task_id_from(inputs):
    if not isinstance(inputs, dict):
        return None, False
    for k in ("task_id", "id"):
        if inputs.get(k) is not None:
            v = _to_int(inputs.get(k))
            return v, v is not None
    for container_key in ("params", "path_params", "route_params"):
        c = inputs.get(container_key)
        if isinstance(c, dict):
            for k in ("task_id", "id"):
                if c.get(k) is not None:
                    v = _to_int(c.get(k))
                    return v, v is not None
    path = inputs.get("path") or inputs.get("route") or inputs.get("url") or ""
    m = re.search(r"/tasks/(\d+)", str(path))
    if m:
        return int(m.group(1)), True
    return None, False

def _body(inputs):
    if not isinstance(inputs, dict):
        return {}
    b = inputs.get("body")
    if isinstance(b, dict):
        return b
    return inputs

def _valid_due_date(v):
    if v is None:
        return True
    if not isinstance(v, str):
        return False
    s = v.strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", s):
        return False
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except Exception:
        return False

def _get_project(call_db, project_id):
    try:
        res = _call_db(call_db, "projects", "get_by_id", {"id": project_id})
    except Exception:
        return None
    proj = _unwrap(res, "project", "item", "row")
    if isinstance(proj, dict) and proj.get("id") is not None:
        return proj
    return None

def _get_task(call_db, task_id):
    try:
        res = _call_db(call_db, "tasks", "get_by_id", {"id": task_id})
    except Exception:
        return None
    task = _unwrap(res, "task", "item", "row")
    if isinstance(task, dict) and task.get("id") is not None:
        return task
    # unwrap may return dict without id if empty
    if isinstance(task, dict) and task:
        return task
    return None

def _pos_int(v):
    iv = _to_int(v)
    return iv if iv is not None and iv > 0 else None

def _seq_effective(inputs, seq):
    if not isinstance(inputs, dict):
        return None
    for container_key, field_name in seq:
        src = inputs if container_key is None else inputs.get(container_key)
        if isinstance(src, dict):
            v = _pos_int(src.get(field_name))
            if v is not None:
                return v
    return None

def _nested_effective(inputs, primary_keys):
    # defensive: nested containers inside params/body/data/request/query etc.
    if not isinstance(inputs, dict):
        return None
    for ck in ("params", "body", "data", "request", "query", "path_params", "route_params"):
        c = inputs.get(ck)
        if isinstance(c, dict):
            for ck2 in ("params", "body", "data", "request", "query", "path_params", "route_params"):
                c2 = c.get(ck2)
                if isinstance(c2, dict):
                    for k in primary_keys:
                        v = _pos_int(c2.get(k))
                        if v is not None:
                            return v
    return None

def _effective_project_id(inputs):
    seq = [(None, "project_id"), (None, "id"), ("params", "id"), ("params", "project_id"), ("body", "project_id"), ("body", "id"), ("data", "project_id"), ("data", "id"), ("request", "project_id"), ("request", "id"), ("query", "project_id"), ("query", "id"), ("path_params", "project_id"), ("path_params", "id"), ("route_params", "project_id"), ("route_params", "id")]
    v = _seq_effective(inputs, seq)
    if v is not None:
        return v
    v = _nested_effective(inputs, ("project_id", "id"))
    if v is not None:
        return v
    for src in [inputs] + [inputs.get(k) for k in ("params", "body", "data", "request", "query", "path_params", "route_params") if isinstance(inputs, dict)]:
        if isinstance(src, dict):
            path = src.get("path") or src.get("route") or src.get("url") or ""
            m = re.search(r"/projects/(\d+)", str(path))
            if m:
                return int(m.group(1))
    return None

def _effective_task_id(inputs):
    seq = [(None, "id"), (None, "task_id"), ("params", "id"), ("params", "task_id"), ("body", "id"), ("body", "task_id"), ("data", "id"), ("data", "task_id"), ("request", "id"), ("request", "task_id"), ("query", "id"), ("query", "task_id"), ("path_params", "id"), ("path_params", "task_id"), ("route_params", "id"), ("route_params", "task_id")]
    v = _seq_effective(inputs, seq)
    if v is not None:
        return v
    v = _nested_effective(inputs, ("id", "task_id"))
    if v is not None:
        return v
    for src in [inputs] + [inputs.get(k) for k in ("params", "body", "data", "request", "query", "path_params", "route_params") if isinstance(inputs, dict)]:
        if isinstance(src, dict):
            path = src.get("path") or src.get("route") or src.get("url") or ""
            m = re.search(r"/tasks/(\d+)", str(path))
            if m:
                return int(m.group(1))
    return None

def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    call_db = transport.get("call_db")
    if not callable(call_db):
        return _err(500, "db unavailable")
    action = transport.get("action") or inputs.get("action") or ""
    action = str(action).strip()
    alias = {"list": "tasks_list", "create": "tasks_create", "update": "tasks_update", "delete": "tasks_delete", "tasks.list": "tasks_list", "tasks.create": "tasks_create", "tasks.update": "tasks_update", "tasks.delete": "tasks_delete"}
    action = alias.get(action, action)
    if not action:
        method = str(inputs.get("method") or transport.get("method") or "").upper()
        path = str(inputs.get("path") or "")
        if "/tasks" in path and method == "GET":
            action = "tasks_list"
        elif "/tasks" in path and method == "POST":
            action = "tasks_create"
        elif "/tasks" in path and method in ("PATCH", "PUT"):
            action = "tasks_update"
        elif "/tasks" in path and method == "DELETE":
            action = "tasks_delete"
    if action not in ("tasks_list", "tasks_create", "tasks_update", "tasks_delete"):
        return _err(400, "unknown action")
    # DERIVE EFFECTIVE ID FIRST, before auth/membership/validation; do not 400 here
    if action in ("tasks_list", "tasks_create"):
        _eff_pid = _effective_project_id(inputs)
        if _eff_pid is not None:
            inputs["project_id"] = _eff_pid
            inputs["id"] = _eff_pid
    elif action in ("tasks_update", "tasks_delete"):
        _eff_tid = _effective_task_id(inputs)
        if _eff_tid is not None:
            inputs["id"] = _eff_tid
            inputs["task_id"] = _eff_tid
    user, session, auth_err = _auth(inputs, transport, call_db)
    if auth_err:
        return auth_err
    body = _body(inputs)
    # merged view for fields: body takes precedence but inputs also
    def field(name, default=None):
        if isinstance(body, dict) and name in body:
            return body[name]
        return inputs.get(name, default)
    if action == "tasks_list":
        project_id, ok_id = _project_id_from(inputs)
        # project_id may be in body for list? prefer inputs project_id already handled; also check field
        if project_id is None:
            pid = _to_int(field("project_id"))
            if pid is not None:
                project_id, ok_id = pid, True
        if not ok_id or project_id is None:
            return _err(400, "invalid project id")
        # status validation
        status = field("status")
        if status is not None and status != "":
            if status not in STATUSES:
                return _err(400, "invalid status")
        else:
            status = None
        assignee_raw = field("assignee_id")
        assignee_id = None
        if assignee_raw is not None and assignee_raw != "":
            assignee_id = _to_int(assignee_raw)
            if assignee_id is None:
                return _err(400, "invalid assignee_id")
        search = field("search") or field("q") or field("title") or None
        if search is not None:
            search = str(search)
        page_raw = field("page", 1)
        page = _to_int(page_raw) if page_raw is not None else 1
        if page is None or page < 1:
            return _err(400, "invalid page")
        limit_raw = field("limit", 20)
        limit = _to_int(limit_raw) if limit_raw is not None else 20
        if limit is None or limit < 1:
            return _err(400, "invalid limit")
        if limit > 100:
            limit = 100
        offset = (page - 1) * limit
        project = _get_project(call_db, project_id)
        if project is None:
            return _err(404, "project not found")
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden")
        payload = {"project_id": project_id, "limit": limit, "offset": offset}
        if status is not None:
            payload["status"] = status
        if assignee_id is not None:
            payload["assignee_id"] = assignee_id
        if search:
            payload["search"] = search
        try:
            res = _call_db(call_db, "tasks", "list_by_project", payload)
        except Exception as e:
            return _err(500, str(e) or "internal error")
        items = []
        total = 0
        if isinstance(res, dict):
            items = res.get("items") or res.get("tasks") or res.get("rows") or []
            total = res.get("total")
            if total is None:
                total = len(items) if isinstance(items, list) else 0
        elif isinstance(res, list):
            items = res
            total = len(res)
        return _ok(200, {"items": items, "total": int(total), "page": page, "limit": limit})
    if action == "tasks_create":
        project_id, ok_id = _project_id_from(inputs)
        if project_id is None:
            pid = _to_int(field("project_id"))
            if pid is not None:
                project_id, ok_id = pid, True
        if not ok_id or project_id is None:
            return _err(400, "invalid project id")
        title_raw = field("title")
        if title_raw is None or not str(title_raw).strip():
            return _err(400, "title required")
        title = str(title_raw).strip()
        status = field("status", "todo")
        if status is None or status == "":
            status = "todo"
        if status not in STATUSES:
            return _err(400, "invalid status")
        due_date = field("due_date")
        if due_date is not None and due_date != "":
            if not _valid_due_date(due_date):
                return _err(400, "invalid due_date")
            due_date = str(due_date).strip()
        else:
            due_date = None
        assignee_raw = field("assignee_id")
        assignee_id = None
        if assignee_raw is not None and assignee_raw != "":
            assignee_id = _to_int(assignee_raw)
            if assignee_id is None:
                return _err(400, "invalid assignee_id")
        description = field("description")
        if description is not None:
            description = str(description)
        project = _get_project(call_db, project_id)
        if project is None:
            return _err(404, "project not found")
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden")
        if assignee_id is not None:
            try:
                mres = _call_db(call_db, "memberships", "is_member", {"user_id": assignee_id, "project_id": project_id})
            except Exception:
                return _err(400, "assignee is not a project member")
            if not _is_member_result(mres):
                return _err(400, "assignee is not a project member")
        payload = {"project_id": project_id, "title": title, "status": status, "assignee_id": assignee_id, "due_date": due_date}
        if description is not None:
            payload["description"] = description
        try:
            res = _call_db(call_db, "tasks", "create_task", payload)
        except Exception as e:
            return _err(500, str(e) or "internal error")
        task = _unwrap(res, "task", "item", "row")
        if isinstance(task, dict) and task:
            data = dict(task)
            data.setdefault("task", task)
            data.setdefault("item", task)
            return _ok(201, data)
        # fallback construct from payload + id if present
        if isinstance(res, dict) and res.get("id"):
            return _ok(201, dict(res))
        return _ok(201, {"task": res, "item": res})
    if action == "tasks_update":
        task_id, ok_id = _task_id_from(inputs)
        if task_id is None:
            tid = _to_int(field("task_id") or field("id"))
            if tid is not None:
                task_id, ok_id = tid, True
        if not ok_id or task_id is None:
            return _err(400, "invalid task id")
        existing = _get_task(call_db, task_id)
        if existing is None:
            return _err(404, "task not found")
        project_id = existing.get("project_id")
        if project_id is not None:
            # optionally verify project exists? spec says membership on task.project_id
            pass
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden")
        version_raw = field("version")
        if version_raw is None:
            version_raw = field("expected_version")
        version = _to_int(version_raw) if version_raw is not None else None
        if version is None:
            return _err(400, "version required")
        payload = {"id": task_id, "expected_version": version}
        if "title" in body or "title" in inputs:
            t = field("title")
            if t is None or not str(t).strip():
                return _err(400, "invalid title")
            payload["title"] = str(t).strip()
        if "description" in body or "description" in inputs:
            d = field("description")
            payload["description"] = str(d) if d is not None else None
        if "status" in body or "status" in inputs:
            s = field("status")
            if s not in STATUSES:
                return _err(400, "invalid status")
            payload["status"] = s
        if "due_date" in body or "due_date" in inputs:
            dd = field("due_date")
            if dd is not None and dd != "":
                if not _valid_due_date(dd):
                    return _err(400, "invalid due_date")
                payload["due_date"] = str(dd).strip()
            else:
                payload["due_date"] = None
        # assignee handling
        if "assignee_id" in body or "assignee_id" in inputs:
            araw = field("assignee_id")
            if araw is None or araw == "":
                payload["assignee_id"] = None
            else:
                aid = _to_int(araw)
                if aid is None:
                    return _err(400, "invalid assignee_id")
                payload["assignee_id"] = aid
                try:
                    mres = _call_db(call_db, "memberships", "is_member", {"user_id": aid, "project_id": project_id})
                except Exception:
                    return _err(400, "assignee is not a project member")
                if not _is_member_result(mres):
                    return _err(400, "assignee is not a project member")
        else:
            payload["assignee_id"] = existing.get("assignee_id")
        try:
            res = _call_db(call_db, "tasks", "update_with_version", payload)
        except Exception as e:
            return _err(500, str(e) or "internal error")
        updated = _unwrap(res, "task", "item", "row")
        if updated is None or (isinstance(updated, dict) and not updated) or (isinstance(res, dict) and res.get("error")):
            # distinguish stale version when task exists
            return _err(409, "stale version")
        if isinstance(updated, dict) and updated.get("id") is not None:
            data = dict(updated)
            data.setdefault("task", updated)
            data.setdefault("item", updated)
            return _ok(200, data)
        if isinstance(res, dict) and res:
            # if res is wrapper without row, treat as stale if no id
            if "id" not in res and "task" not in res and "item" not in res and "row" not in res:
                return _err(409, "stale version")
            return _ok(200, dict(res))
        return _err(409, "stale version")
    if action == "tasks_delete":
        task_id, ok_id = _task_id_from(inputs)
        if task_id is None:
            tid = _to_int(field("task_id") or field("id"))
            if tid is not None:
                task_id, ok_id = tid, True
        if not ok_id or task_id is None:
            return _err(400, "invalid task id")
        existing = _get_task(call_db, task_id)
        if existing is None:
            return _err(404, "task not found")
        project_id = existing.get("project_id")
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden")
        try:
            _call_db(call_db, "comments", "delete_by_task", {"task_id": task_id})
            _call_db(call_db, "tasks", "delete_task", {"id": task_id})
        except Exception as e:
            return _err(500, str(e) or "internal error")
        return _ok(200, {"deleted": True, "id": task_id})
    return _err(400, "unknown action")
