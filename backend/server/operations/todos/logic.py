import os


def _response(status, body):
    result = {"_response": {"status": status, "body": body}}
    if isinstance(body, dict):
        for k, v in body.items():
            result[k] = v
    elif isinstance(body, list):
        result["todos"] = body
        result["data"] = body
    return result


def _error(status, message):
    return _response(status, {"error": str(message)})


def _source(inputs):
    # Merge possible containers: body/payload/data/params/path_params
    merged = {}
    if isinstance(inputs, dict):
        for key in ("payload", "body", "data", "params", "path_params"):
            val = inputs.get(key)
            if isinstance(val, dict):
                merged.update(val)
        merged.update(inputs)
        # body may be JSON string
        body = inputs.get("body")
        if isinstance(body, str):
            try:
                import json as _json
                parsed = _json.loads(body)
                if isinstance(parsed, dict):
                    merged.update(parsed)
            except Exception:
                merged["_invalid_json"] = True
    return merged


def _parse_id(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, float):
        if value.is_integer() and value > 0:
            return int(value)
        return None
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        # allow only digits (positive int)
        if s.isdigit():
            iv = int(s)
            return iv if iv > 0 else None
        return None
    return None


def _normalize_todo(todo):
    if not isinstance(todo, dict):
        return todo
    out = dict(todo)
    if "id" in out:
        try:
            out["id"] = int(out["id"])
        except Exception:
            pass
    if "done" in out:
        d = out["done"]
        if isinstance(d, bool):
            out["done"] = d
        elif isinstance(d, int):
            out["done"] = bool(d)
        elif isinstance(d, str):
            out["done"] = d.strip().lower() in ("true", "1", "yes")
        else:
            out["done"] = bool(d)
    if "title" in out and isinstance(out["title"], str):
        out["title"] = out["title"]
    if "created_at" in out and out["created_at"] is not None:
        out["created_at"] = str(out["created_at"])
    return out


def _call_db(transport, action, payload):
    return transport["call_db"]("todos", action, payload)


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    # PORT read only if needed, never hardcoded (via os.environ)
    _port = os.environ.get("PORT")
    action = None
    if isinstance(transport, dict):
        action = transport.get("action")
    if not action:
        action = inputs.get("action")
    if not action and isinstance(inputs.get("payload"), dict):
        action = inputs["payload"].get("action")
    if not action:
        action = inputs.get("route_id") or inputs.get("route") or inputs.get("operation")
    if isinstance(action, str):
        action = action.strip()
    src = _source(inputs)
    # Also check path_params id precedence for path id
    # Dispatch
    try:
        if action == "health":
            return _response(200, {"status": "ok"})

        if action == "list_todos":
            try:
                result = _call_db(transport, "list_todos", {})
            except Exception as e:
                return _error(500, str(e) or "internal error")
            if isinstance(result, dict) and result.get("error"):
                return _error(500, result.get("error"))
            todos = []
            if isinstance(result, dict):
                todos = result.get("todos") or result.get("rows") or result.get("data") or []
            elif isinstance(result, list):
                todos = result
            if not isinstance(todos, list):
                todos = []
            normalized = [_normalize_todo(t) for t in todos]
            return _response(200, normalized)

        if action == "create_todo":
            if src.get("_invalid_json"):
                return _error(400, "invalid JSON")
            # title required from src (body/payload/direct)
            if "title" not in src or src.get("title") is None:
                return _error(400, "title is required")
            title_raw = src.get("title")
            if not isinstance(title_raw, str):
                return _error(400, "title must be a string")
            title = title_raw.strip()
            if len(title) < 1 or len(title) > 100:
                return _error(400, "title must be 1-100 characters")
            try:
                result = _call_db(transport, "create_todo", {"title": title})
            except Exception as e:
                return _error(500, str(e) or "internal error")
            if isinstance(result, dict) and result.get("error"):
                return _error(500, result.get("error"))
            todo = None
            if isinstance(result, dict):
                if isinstance(result.get("todo"), dict):
                    todo = _normalize_todo(result["todo"])
                    if "id" not in todo and result.get("id") is not None:
                        todo["id"] = result["id"]
                elif result.get("id") is not None:
                    todo = _normalize_todo({"id": result["id"], "title": title, "done": False, "created_at": result.get("created_at", "")})
                    # preserve any extra fields from result
                    for k, v in result.items():
                        if k not in ("todo", "id") and k not in todo:
                            todo[k] = v
                else:
                    todo = _normalize_todo(result)
            if todo is None:
                return _error(500, "internal error")
            # Ensure defaults if DB omitted
            if "title" not in todo:
                todo["title"] = title
            if "done" not in todo:
                todo["done"] = False
            if "created_at" not in todo:
                todo["created_at"] = ""
            return _response(201, todo)

        if action == "update_todo":
            raw_id = src.get("id")
            # path_params may hold id as string; src already merged but direct inputs id takes precedence - check path_params explicitly if id missing/invalid?
            if isinstance(inputs.get("path_params"), dict) and "id" in inputs["path_params"]:
                raw_id = inputs["path_params"]["id"]
            todo_id = _parse_id(raw_id)
            if todo_id is None:
                return _error(404, "todo not found")
            if "done" not in src:
                return _error(400, "done is required")
            done_val = src.get("done")
            if type(done_val) is not bool:
                return _error(400, "done must be a boolean")
            # Existence check via get_todo (best effort, also rely on update found)
            try:
                get_result = _call_db(transport, "get_todo", {"id": todo_id})
            except Exception as e:
                return _error(500, str(e) or "internal error")
            if isinstance(get_result, dict) and get_result.get("error"):
                return _error(500, get_result.get("error"))
            if isinstance(get_result, dict) and "found" in get_result and not get_result.get("found"):
                return _error(404, "todo not found")
            try:
                result = _call_db(transport, "update_todo", {"id": todo_id, "done": done_val})
            except Exception as e:
                return _error(500, str(e) or "internal error")
            if isinstance(result, dict) and result.get("error"):
                return _error(500, result.get("error"))
            if isinstance(result, dict) and "found" in result and not result.get("found"):
                return _error(404, "todo not found")
            todo = None
            if isinstance(result, dict) and isinstance(result.get("todo"), dict):
                todo = _normalize_todo(result["todo"])
            elif isinstance(get_result, dict) and isinstance(get_result.get("todo"), dict):
                todo = _normalize_todo(get_result["todo"])
                todo["done"] = done_val
                todo["id"] = todo_id
            else:
                todo = {"id": todo_id, "done": done_val}
                if isinstance(result, dict):
                    for k, v in result.items():
                        if k not in ("found", "todo"):
                            todo[k] = v
                todo = _normalize_todo(todo)
            return _response(200, todo)

        if action == "delete_todo":
            raw_id = src.get("id")
            if isinstance(inputs.get("path_params"), dict) and "id" in inputs["path_params"]:
                raw_id = inputs["path_params"]["id"]
            todo_id = _parse_id(raw_id)
            if todo_id is None:
                return _error(404, "todo not found")
            try:
                result = _call_db(transport, "delete_todo", {"id": todo_id})
            except Exception as e:
                return _error(500, str(e) or "internal error")
            if isinstance(result, dict) and result.get("error"):
                return _error(500, result.get("error"))
            if isinstance(result, dict):
                found = result.get("found")
                deleted = result.get("deleted")
                if found is False or deleted is False:
                    return _error(404, "todo not found")
            return _response(200, {"ok": True, "id": todo_id})

        # Unknown / missing action
        if not action:
            return _error(400, "action is required")
        return _error(400, "unknown action")
    except Exception as e:
        return _error(500, str(e) or "internal error")
