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

def _err(status, msg, action=None):
    if action == "tasks_list":
        return {"items": [], "limit": None, "page": None, "total": None, "error": msg, "status": status}
    if action == "tasks_create" or action == "tasks_update":
        return {"id": None, "item": None, "task": None, "error": msg, "status": status}
    if action == "tasks_delete":
        return {"deleted": None, "id": None, "error": msg, "status": status}
    return {"error": msg, "status": status}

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

def _collect_dicts(root):
    out = []
    seen = set()
    stack = [root]
    while stack:
        cur = stack.pop(0)
        if isinstance(cur, dict):
            oid = id(cur)
            if oid in seen:
                continue
            seen.add(oid)
            out.append(cur)
            for kk, vv in cur.items():
                if isinstance(kk, str) and kk.lower() == "call_db":
                    continue
                if isinstance(vv, dict):
                    stack.append(vv)
                elif isinstance(vv, list):
                    for item in vv:
                        if isinstance(item, dict):
                            stack.append(item)
    return out

def _get_token(inputs, transport):
    sources = []
    if isinstance(inputs, dict):
        sources.extend(_collect_dicts(inputs))
    if isinstance(transport, dict):
        sources.extend(_collect_dicts(transport))
    for src in sources:
        val = _ci_get(src, "authorization")
        if val:
            tok = _strip_bearer(val)
            if tok:
                return tok
    for src in sources:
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
                    if k == "ok" and "is_member" not in result and "result" not in result:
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
    attempts = []
    for tname in (primary, alternate):
        attempts.append((tname, action, payload))
    last_exc = None
    for tname, act, pl in attempts:
        try:
            return call_db(tname, act, pl)
        except Exception as e:
            last_exc = e
            continue
    for tname in (primary, alternate):
        try:
            return call_db({"table": tname, "action": action, "payload": payload})
        except Exception as e:
            last_exc = e
            continue
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("db unavailable")

def _auth(inputs, transport, call_db, action=None):
    token = _get_token(inputs, transport)
    if not token:
        return None, None, _err(401, "unauthorized", action)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    try:
        res = _call_db(call_db, "sessions", "get_by_token_hash", {"token_hash": token_hash})
    except Exception:
        return None, None, _err(401, "unauthorized", action)
    session = _unwrap(res, "session", "item", "row", "data")
    if not session or not isinstance(session, dict):
        return None, None, _err(401, "unauthorized", action)
    exp = _parse_dt(session.get("expires_at"))
    now = datetime.now(timezone.utc)
    if exp is None or exp <= now:
        return None, None, _err(401, "unauthorized", action)
    user_id = session.get("user_id")
    if user_id is None:
        return None, None, _err(401, "unauthorized", action)
    try:
        ures = _call_db(call_db, "users", "get_by_id", {"id": user_id})
    except Exception:
        return None, None, _err(401, "unauthorized", action)
    user = _unwrap(ures, "user", "item", "row", "data")
    if not user or not isinstance(user, dict) or user.get("id") is None:
        return None, None, _err(401, "unauthorized", action)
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
    for container_key in ("params", "path_params", "route_params"):
        c = inputs.get(container_key)
        if isinstance(c, dict):
            for k in ("project_id", "id", "projectId"):
                if c.get(k) is not None:
                    v = _to_int(c.get(k))
                    return v, v is not None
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
    proj = _unwrap(res, "project", "item", "row", "data")
    if isinstance(proj, dict) and proj.get("id") is not None:
        return proj
    return None

def _get_task(call_db, task_id):
    try:
        res = _call_db(call_db, "tasks", "get_by_id", {"id": task_id})
    except Exception:
        return None
    task = _unwrap(res, "task", "item", "row", "data")
    if isinstance(task, dict) and task.get("id") is not None:
        return task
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

def _row_from(res):
    row = _unwrap(res, "task", "item", "row", "data")
    if isinstance(row, dict) and row:
        return row
    if isinstance(res, dict) and res.get("id") is not None:
        return res
    return row

def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    call_db = transport.get("call_db")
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
    if not callable(call_db):
        return _err(500, "db unavailable", action if action in ("tasks_list", "tasks_create", "tasks_update", "tasks_delete") else None)
    if action not in ("tasks_list", "tasks_create", "tasks_update", "tasks_delete"):
        return _err(400, "unknown action", None)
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
    user, session, auth_err = _auth(inputs, transport, call_db, action)
    if auth_err:
        return auth_err
    body = _body(inputs)
    def field(name, default=None):
        if isinstance(body, dict) and name in body:
            return body[name]
        return inputs.get(name, default)
    if action == "tasks_list":
        project_id, ok_id = _project_id_from(inputs)
        if project_id is None:
            pid = _to_int(field("project_id"))
            if pid is not None:
                project_id, ok_id = pid, True
        if not ok_id or project_id is None:
            return _err(400, "invalid project id", action)
        status = field("status")
        if status is not None and status != "":
            if status not in STATUSES:
                return _err(400, "invalid status", action)
        else:
            status = None
        assignee_raw = field("assignee_id")
        assignee_id = None
        if assignee_raw is not None and assignee_raw != "":
            assignee_id = _to_int(assignee_raw)
            if assignee_id is None:
                return _err(400, "invalid assignee_id", action)
        search = field("search") or field("q") or field("title") or None
        if search is not None:
            search = str(search)
        page_raw = field("page", 1)
        page = _to_int(page_raw) if page_raw is not None else 1
        if page is None or page < 1:
            return _err(400, "invalid page", action)
        limit_raw = field("limit", 20)
        limit = _to_int(limit_raw) if limit_raw is not None else 20
        if limit is None or limit < 1:
            return _err(400, "invalid limit", action)
        if limit > 100:
            limit = 100
        offset = (page - 1) * limit
        project = _get_project(call_db, project_id)
        if project is None:
            return _err(404, "project not found", action)
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden", action)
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
            return _err(500, str(e) or "internal error", action)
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
        return {"items": items, "total": int(total), "page": page, "limit": limit}
    if action == "tasks_create":
        project_id, ok_id = _project_id_from(inputs)
        if project_id is None:
            pid = _to_int(field("project_id"))
            if pid is not None:
                project_id, ok_id = pid, True
        if not ok_id or project_id is None:
            return _err(400, "invalid project id", action)
        title_raw = field("title")
        if title_raw is None or not str(title_raw).strip():
            return _err(400, "title required", action)
        title = str(title_raw).strip()
        status = field("status", "todo")
        if status is None or status == "":
            status = "todo"
        if status not in STATUSES:
            return _err(400, "invalid status", action)
        due_date = field("due_date")
        if due_date is not None and due_date != "":
            if not _valid_due_date(due_date):
                return _err(400, "invalid due_date", action)
            due_date = str(due_date).strip()
        else:
            due_date = None
        assignee_raw = field("assignee_id")
        assignee_id = None
        if assignee_raw is not None and assignee_raw != "":
            assignee_id = _to_int(assignee_raw)
            if assignee_id is None:
                return _err(400, "invalid assignee_id", action)
        description = field("description")
        if description is not None:
            description = str(description)
        project = _get_project(call_db, project_id)
        if project is None:
            return _err(404, "project not found", action)
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden", action)
        if assignee_id is not None:
            try:
                mres = _call_db(call_db, "memberships", "is_member", {"user_id": assignee_id, "project_id": project_id})
            except Exception:
                return _err(400, "assignee is not a project member", action)
            if not _is_member_result(mres):
                return _err(400, "assignee is not a project member", action)
        payload = {"project_id": project_id, "title": title, "status": status, "assignee_id": assignee_id, "due_date": due_date}
        if description is not None:
            payload["description"] = description
        try:
            res = _call_db(call_db, "tasks", "create_task", payload)
        except Exception as e:
            return _err(500, str(e) or "internal error", action)
        row = _row_from(res)
        if isinstance(row, dict) and row:
            rid = row.get("id")
            if rid is None and isinstance(res, dict):
                rid = res.get("id")
            return {"id": rid, "item": row, "task": row}
        return {"id": None, "item": row, "task": row}
    if action == "tasks_update":
        task_id, ok_id = _task_id_from(inputs)
        if task_id is None:
            tid = _to_int(field("task_id") or field("id"))
            if tid is not None:
                task_id, ok_id = tid, True
        if not ok_id or task_id is None:
            return _err(400, "invalid task id", action)
        existing = _get_task(call_db, task_id)
        if existing is None:
            return _err(404, "task not found", action)
        project_id = existing.get("project_id")
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden", action)
        version_raw = field("version")
        if version_raw is None:
            version_raw = field("expected_version")
        version = _to_int(version_raw) if version_raw is not None else None
        if version is None:
            return _err(400, "version required", action)
        payload = {"id": task_id, "expected_version": version}
        if "title" in body or "title" in inputs:
            t = field("title")
            if t is None or not str(t).strip():
                return _err(400, "invalid title", action)
            payload["title"] = str(t).strip()
        if "description" in body or "description" in inputs:
            d = field("description")
            payload["description"] = str(d) if d is not None else None
        if "status" in body or "status" in inputs:
            s = field("status")
            if s not in STATUSES:
                return _err(400, "invalid status", action)
            payload["status"] = s
        if "due_date" in body or "due_date" in inputs:
            dd = field("due_date")
            if dd is not None and dd != "":
                if not _valid_due_date(dd):
                    return _err(400, "invalid due_date", action)
                payload["due_date"] = str(dd).strip()
            else:
                payload["due_date"] = None
        if "assignee_id" in body or "assignee_id" in inputs:
            araw = field("assignee_id")
            if araw is None or araw == "":
                payload["assignee_id"] = None
            else:
                aid = _to_int(araw)
                if aid is None:
                    return _err(400, "invalid assignee_id", action)
                payload["assignee_id"] = aid
                try:
                    mres = _call_db(call_db, "memberships", "is_member", {"user_id": aid, "project_id": project_id})
                except Exception:
                    return _err(400, "assignee is not a project member", action)
                if not _is_member_result(mres):
                    return _err(400, "assignee is not a project member", action)
        else:
            payload["assignee_id"] = existing.get("assignee_id")
        try:
            res = _call_db(call_db, "tasks", "update_with_version", payload)
        except Exception as e:
            return _err(500, str(e) or "internal error", action)
        updated = _row_from(res)
        if updated is None or (isinstance(updated, dict) and not updated) or (isinstance(res, dict) and res.get("error")):
            return _err(409, "stale version", action)
        if isinstance(updated, dict) and updated.get("id") is not None:
            return {"id": updated.get("id"), "item": updated, "task": updated}
        if isinstance(res, dict) and res:
            if "id" not in res and "task" not in res and "item" not in res and "row" not in res:
                return _err(409, "stale version", action)
            row = updated if isinstance(updated, dict) else res
            rid = row.get("id") if isinstance(row, dict) else None
            return {"id": rid, "item": row, "task": row}
        return _err(409, "stale version", action)
    if action == "tasks_delete":
        task_id, ok_id = _task_id_from(inputs)
        if task_id is None:
            tid = _to_int(field("task_id") or field("id"))
            if tid is not None:
                task_id, ok_id = tid, True
        if not ok_id or task_id is None:
            return _err(400, "invalid task id", action)
        existing = _get_task(call_db, task_id)
        if existing is None:
            return _err(404, "task not found", action)
        project_id = existing.get("project_id")
        if not _authorized(call_db, user, project_id):
            return _err(403, "forbidden", action)
        try:
            _call_db(call_db, "comments", "delete_by_task", {"task_id": task_id})
            _call_db(call_db, "tasks", "delete_task", {"id": task_id})
        except Exception as e:
            return _err(500, str(e) or "internal error", action)
        return {"deleted": True, "id": task_id}
    return _err(400, "unknown action", action)
