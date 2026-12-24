import os
import secrets
import hmac
import hashlib
import base64
import time
import json

STATUSES = ("todo", "doing", "done")

def _resp(status, body):
    return {"_response": {"status": status, "body": body}}

def _err(status, msg):
    return _resp(status, {"error": msg})

def _b64url_decode(s):
    if not isinstance(s, str):
        return None
    s = s.strip()
    pad = '=' * (-len(s) % 4)
    try:
        return base64.urlsafe_b64decode(s + pad)
    except Exception:
        return None

def _secret():
    v = os.environ.get('TOKEN_SECRET')
    if isinstance(v, str) and v.strip():
        return v.strip()
    generated = secrets.token_hex(32)
    os.environ['TOKEN_SECRET'] = generated
    return str(generated)

def _verify_token(inputs, transport):
    auth = None
    headers_list = []
    if isinstance(inputs, dict):
        if isinstance(inputs.get('headers'), dict):
            headers_list.append(inputs.get('headers'))
        if isinstance(inputs.get('header'), dict):
            headers_list.append(inputs.get('header'))
    if isinstance(transport, dict):
        if isinstance(transport.get('headers'), dict):
            headers_list.append(transport.get('headers'))
        if isinstance(transport.get('header'), dict):
            headers_list.append(transport.get('header'))
    for headers in headers_list:
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() in ('authorization', 'token'):
                auth = v
                break
        if auth:
            break
    if not auth and isinstance(inputs, dict):
        for k, v in inputs.items():
            if isinstance(k, str) and k.lower() in ('authorization', 'token'):
                auth = v
                break
    if not auth and isinstance(transport, dict):
        for k, v in transport.items():
            if isinstance(k, str) and k.lower() in ('authorization', 'token'):
                auth = v
                break
    if not isinstance(auth, str) or not auth.strip():
        return None
    auth = auth.strip()
    if auth.lower().startswith('bearer '):
        token = auth[7:].strip()
    else:
        token = auth.strip()
    if not token:
        return None
    parts = token.split('.')
    if len(parts) != 2:
        return None
    payload_b64 = parts[0].strip()
    sig_b64 = parts[1].strip()
    if not payload_b64 or not sig_b64:
        return None
    expected_sig = base64.urlsafe_b64encode(hmac.new(str(_secret()).encode(), payload_b64.encode(), hashlib.sha256).digest()).decode().rstrip('=')
    if not hmac.compare_digest(expected_sig, sig_b64):
        return None
    payload_raw = _b64url_decode(payload_b64)
    if payload_raw is None:
        return None
    try:
        payload = json.loads(payload_raw.decode())
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    exp_raw = payload.get('exp')
    if isinstance(exp_raw, bool):
        return None
    try:
        exp = int(exp_raw)
    except Exception:
        return None
    if not exp > int(time.time()):
        return None
    uid = payload.get('sub')
    if isinstance(uid, bool) or not isinstance(uid, int):
        return None
    if uid <= 0:
        return None
    email = payload.get('email')
    if not isinstance(email, str) or not email.strip():
        return None
    role = payload.get('role')
    if not isinstance(role, str) or not role.strip():
        return None
    # canonical strict presence: sub/email/role required
    # no fallback to user_id/id, no default role/email
    return {'user_id': uid, 'role': role, 'email': email, 'payload': payload}

def _call(transport, table, action, payload):
    try:
        result = transport['call_db'](table, action, payload)
    except Exception as e:
        return {"error": str(e)}
    if result is None:
        return {}
    if isinstance(result, dict):
        return result
    return {"result": result}

def _is_member(transport, project_id, user_id, role):
    if role == "admin":
        return True
    res = _call(transport, "db/memberships", "get_membership", {"project_id": int(project_id), "user_id": int(user_id)})
    if res.get("found") is True:
        return True
    if res.get("membership"):
        return True
    return False

def _coerce_path_id(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        if isinstance(v, int):
            iv = v
        elif isinstance(v, str):
            s = v.strip()
            if not s:
                return None
            iv = int(s)
        else:
            return None
    except Exception:
        return None
    if iv <= 0:
        return None
    return iv

def _get_path_id(inputs, *names):
    if not isinstance(inputs, dict):
        return None
    # params nested
    for container_key in ("params", "path", "path_params"):
        c = inputs.get(container_key)
        if isinstance(c, dict):
            for n in names:
                if n in c:
                    v = _coerce_path_id(c.get(n))
                    if v is not None:
                        return v
                    else:
                        return None
    for n in names:
        if n in inputs:
            return _coerce_path_id(inputs.get(n))
    return None

def _get_body(inputs):
    if isinstance(inputs, dict) and isinstance(inputs.get("body"), dict):
        return inputs.get("body")
    return {}

def _get_query(inputs):
    q = {}
    if isinstance(inputs, dict):
        if isinstance(inputs.get("query"), dict):
            q.update(inputs.get("query"))
        # flat query fields
        for k in ("status", "search", "page", "limit", "assignee", "assignee_id"):
            if k in inputs and k not in q:
                q[k] = inputs.get(k)
    return q

def _flat_task(task, fallback=None):
    t = {}
    if isinstance(task, dict):
        t = task
    elif isinstance(fallback, dict):
        t = fallback
    else:
        t = {}
    # if nested task key
    if isinstance(t.get("task"), dict):
        t = t.get("task")
    out = {
        "id": t.get("id"),
        "project_id": t.get("project_id"),
        "title": t.get("title"),
        "description": t.get("description") if t.get("description") is not None else "",
        "status": t.get("status") if t.get("status") is not None else "todo",
        "assignee_id": t.get("assignee_id"),
        "due_date": t.get("due_date"),
        "version": t.get("version") if t.get("version") is not None else 1,
    }
    return out

def _validate_assignee(transport, project_id, assignee_id):
    # assignee_id non-null int already checked
    ures = _call(transport, "db/users", "get_user_by_id", {"id": int(assignee_id)})
    if not ures.get("found") and not ures.get("user"):
        return False
    mres = _call(transport, "db/memberships", "get_membership", {"project_id": int(project_id), "user_id": int(assignee_id)})
    if not mres.get("found") and not mres.get("membership"):
        return False
    return True

def _handle_list(inputs, transport, auth):
    project_id = _get_path_id(inputs, "project_id", "id")
    if project_id is None:
        return _err(404, "project not found")
    pres = _call(transport, "db/projects", "get_project_by_id", {"id": project_id})
    if not pres.get("found") and not pres.get("project"):
        return _err(404, "project not found")
    if not _is_member(transport, project_id, auth["user_id"], auth["role"]):
        return _err(403, "forbidden")
    query = _get_query(inputs)
    status_filter = query.get("status")
    if status_filter is not None and status_filter != "":
        if status_filter not in STATUSES:
            return _err(400, "invalid status")
    else:
        status_filter = None
    assignee_raw = query.get("assignee")
    if assignee_raw is None and "assignee_id" in query:
        assignee_raw = query.get("assignee_id")
    assignee_filter = None
    assignee_is_null = False
    assignee_active = False
    if assignee_raw is not None and assignee_raw != "":
        assignee_active = True
        if isinstance(assignee_raw, str) and assignee_raw == "me":
            assignee_filter = auth["user_id"]
        elif isinstance(assignee_raw, str) and assignee_raw in ("null", "None", "none"):
            assignee_is_null = True
        elif isinstance(assignee_raw, bool):
            return _err(400, "invalid assignee")
        else:
            try:
                assignee_filter = int(assignee_raw)
            except Exception:
                return _err(400, "invalid assignee")
    search = query.get("search")
    if search is not None and not isinstance(search, str):
        search = str(search)
    # page/limit
    try:
        page = int(query.get("page")) if query.get("page") is not None else 1
    except Exception:
        page = 1
    try:
        limit = int(query.get("limit")) if query.get("limit") is not None else 20
    except Exception:
        limit = 20
    if page < 1:
        page = 1
    if limit < 1:
        limit = 20
    if limit > 100:
        limit = 100
    res = _call(transport, "db/tasks", "list_tasks_by_project", {"project_id": project_id})
    tasks = res.get("tasks") if isinstance(res.get("tasks"), list) else []
    filtered = []
    for t in tasks:
        if not isinstance(t, dict):
            continue
        if status_filter and t.get("status") != status_filter:
            continue
        if assignee_active:
            if assignee_is_null:
                if t.get("assignee_id") is not None:
                    continue
            else:
                if t.get("assignee_id") != assignee_filter:
                    continue
        if search:
            title = t.get("title") or ""
            if search.lower() not in str(title).lower():
                continue
        filtered.append(_flat_task(t))
    total = len(filtered)
    start = (page - 1) * limit
    end = start + limit
    paged = filtered[start:end]
    return _resp(200, {"tasks": paged, "total": total, "page": page, "limit": limit})

def _handle_create(inputs, transport, auth):
    project_id = _get_path_id(inputs, "project_id", "id")
    if project_id is None:
        return _err(404, "project not found")
    pres = _call(transport, "db/projects", "get_project_by_id", {"id": project_id})
    if not pres.get("found") and not pres.get("project"):
        return _err(404, "project not found")
    if not _is_member(transport, project_id, auth["user_id"], auth["role"]):
        return _err(403, "forbidden")
    body = _get_body(inputs)
    title = body.get("title")
    if not isinstance(title, str) or not title.strip():
        return _err(400, "title is required")
    title = title.strip() if False else title
    # keep original title but ensure non-empty after strip; store as provided stripped? Use title as-is trimmed of surrounding? Keep original if non-empty
    status = body.get("status", "todo")
    if status is None:
        status = "todo"
    if status not in STATUSES:
        return _err(400, "invalid status")
    description = body.get("description", "")
    if description is None:
        description = ""
    if not isinstance(description, str):
        return _err(400, "invalid description")
    due_date = body.get("due_date") if "due_date" in body else None
    if due_date is not None and not isinstance(due_date, str):
        return _err(400, "invalid due_date")
    assignee_id = body.get("assignee_id") if "assignee_id" in body else None
    if assignee_id is not None:
        if isinstance(assignee_id, bool) or not isinstance(assignee_id, int):
            return _err(400, "invalid assignee")
        if assignee_id <= 0:
            return _err(400, "invalid assignee")
        if not _validate_assignee(transport, project_id, assignee_id):
            return _err(400, "invalid assignee")
    payload = {"project_id": project_id, "title": title, "description": description, "status": status, "due_date": due_date, "assignee_id": assignee_id}
    res = _call(transport, "db/tasks", "create_task", payload)
    if res.get("error"):
        return _err(400, str(res.get("error")))
    task_obj = res.get("task") if isinstance(res.get("task"), dict) else None
    if task_obj:
        flat = _flat_task(task_obj)
    else:
        flat = _flat_task({"id": res.get("id"), "project_id": project_id, "title": title, "description": description, "status": status, "assignee_id": assignee_id, "due_date": due_date, "version": 1})
        # if id present but other fields missing, fill
        if flat.get("id") is not None:
            flat["project_id"] = project_id
            flat["title"] = title
            flat["description"] = description
            flat["status"] = status
            flat["assignee_id"] = assignee_id
            flat["due_date"] = due_date
            if flat.get("version") is None:
                flat["version"] = 1
    # Ensure flat fields present
    if flat.get("project_id") is None:
        flat["project_id"] = project_id
    return _resp(201, flat)

def _handle_update(inputs, transport, auth):
    task_id = _get_path_id(inputs, "id", "task_id")
    if task_id is None:
        return _err(404, "task not found")
    tres = _call(transport, "db/tasks", "get_task_by_id", {"id": task_id})
    if not tres.get("found") and not tres.get("task"):
        return _err(404, "task not found")
    task = tres.get("task") if isinstance(tres.get("task"), dict) else {}
    project_id = task.get("project_id")
    if project_id is None:
        return _err(404, "task not found")
    if not _is_member(transport, project_id, auth["user_id"], auth["role"]):
        return _err(403, "forbidden")
    body = _get_body(inputs)
    if "version" not in body:
        return _err(400, "version is required")
    version = body.get("version")
    if isinstance(version, bool) or not isinstance(version, int):
        return _err(400, "invalid version")
    payload = {"id": task_id, "version": version}
    if "title" in body:
        title = body.get("title")
        if not isinstance(title, str) or not title.strip():
            return _err(400, "invalid title")
        payload["title"] = title
    if "description" in body:
        desc = body.get("description")
        if desc is None:
            desc = ""
        if not isinstance(desc, str):
            return _err(400, "invalid description")
        payload["description"] = desc
    if "status" in body:
        st = body.get("status")
        if st not in STATUSES:
            return _err(400, "invalid status")
        payload["status"] = st
    if "due_date" in body:
        dd = body.get("due_date")
        if dd is not None and not isinstance(dd, str):
            return _err(400, "invalid due_date")
        payload["due_date"] = dd
    if "assignee_id" in body:
        aid = body.get("assignee_id")
        if aid is not None:
            if isinstance(aid, bool) or not isinstance(aid, int) or aid <= 0:
                return _err(400, "invalid assignee")
            if not _validate_assignee(transport, project_id, aid):
                return _err(400, "invalid assignee")
        payload["assignee_id"] = aid
    res = _call(transport, "db/tasks", "update_task", payload)
    if res.get("found") is False:
        return _err(404, "task not found")
    if res.get("error"):
        # treat as conflict if found?
        return _err(400, str(res.get("error")))
    updated = res.get("updated")
    if updated is False:
        # found but not updated -> stale version
        if res.get("found"):
            return _err(409, "version conflict")
        return _err(404, "task not found")
    # success: updated True or task present
    task_obj = res.get("task") if isinstance(res.get("task"), dict) else None
    if task_obj:
        flat = _flat_task(task_obj)
    else:
        merged = dict(task)
        for k in ("title", "description", "status", "due_date", "assignee_id"):
            if k in payload:
                merged[k] = payload[k]
        merged["version"] = version + 1
        flat = _flat_task(merged)
    return _resp(200, flat)

def _handle_delete(inputs, transport, auth):
    task_id = _get_path_id(inputs, "id", "task_id")
    if task_id is None:
        return _err(404, "task not found")
    tres = _call(transport, "db/tasks", "get_task_by_id", {"id": task_id})
    if not tres.get("found") and not tres.get("task"):
        return _err(404, "task not found")
    task = tres.get("task") if isinstance(tres.get("task"), dict) else {}
    project_id = task.get("project_id")
    if project_id is None:
        return _err(404, "task not found")
    if not _is_member(transport, project_id, auth["user_id"], auth["role"]):
        return _err(403, "forbidden")
    _call(transport, "db/comments", "delete_comments_by_task", {"task_id": task_id})
    _call(transport, "db/tasks", "delete_task", {"id": task_id})
    return _resp(200, {"id": task_id, "ok": True, "deleted": True})

def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    # fallback infer from method/path if present
    if not action:
        method = str(inputs.get("method") or transport.get("method") or "").upper()
        path = str(inputs.get("path") or inputs.get("route") or transport.get("path") or "")
        if method == "GET" and "/tasks" in path:
            action = "list_tasks"
        elif method == "POST" and "/tasks" in path:
            action = "create_task"
        elif method in ("PATCH", "PUT") and "/tasks" in path:
            action = "update_task"
        elif method == "DELETE" and "/tasks" in path:
            action = "delete_task"
    auth = _verify_token(inputs, transport)
    if auth is None:
        return _err(401, "unauthorized")
    if action == "list_tasks":
        return _handle_list(inputs, transport, auth)
    elif action == "create_task":
        return _handle_create(inputs, transport, auth)
    elif action == "update_task":
        return _handle_update(inputs, transport, auth)
    elif action == "delete_task":
        return _handle_delete(inputs, transport, auth)
    else:
        return _err(400, "unknown action")

# Confirmed canonical tasks operations: list_tasks/create_task/update_task/delete_task preserved.
