import json
import os
import threading
import uuid
from datetime import datetime, timezone

_LOCK = threading.Lock()


def _path():
    return os.environ.get("DATA_FILE_PATH", "./data/clipvault.json")


def _load():
    path = _path()
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        data = {"users": [], "snippets": [], "collections": []}
        _save(data)
        return data
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = {"users": [], "snippets": [], "collections": []}
        _save(data)
        return data
    if not isinstance(data, dict):
        data = {"users": [], "snippets": [], "collections": []}
    for key in ("users", "snippets", "collections"):
        if not isinstance(data.get(key), list):
            data[key] = []
    return data


def _save(data):
    path = _path()
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")

    if action == "create_collection":
        row = {
            "id": uuid.uuid4().hex,
            "user_id": inputs.get("user_id"),
            "name": inputs.get("name"),
            "color": inputs.get("color"),
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        with _LOCK:
            data = _load()
            data["collections"].append(row)
            _save(data)
        return {"collection": row}

    if action == "get_collection":
        cid = inputs.get("id")
        uid = inputs.get("user_id")
        with _LOCK:
            data = _load()
            for row in data["collections"]:
                if row.get("id") == cid:
                    if uid is not None and row.get("user_id") != uid:
                        return {"collection": None}
                    return {"collection": row}
        return {"collection": None}

    if action == "list_collections":
        uid = inputs.get("user_id")
        with _LOCK:
            data = _load()
            rows = [r for r in data["collections"] if r.get("user_id") == uid]
        return {"collections": rows}

    if action == "delete_collection":
        cid = inputs.get("id")
        uid = inputs.get("user_id")
        deleted = False
        with _LOCK:
            data = _load()
            kept = []
            for row in data["collections"]:
                if row.get("id") == cid and not deleted:
                    if uid is not None and row.get("user_id") != uid:
                        kept.append(row)
                    else:
                        deleted = True
                else:
                    kept.append(row)
            if deleted:
                data["collections"] = kept
                _save(data)
        return {"deleted": deleted, "id": cid}

    return {"error": "unknown action", "action": action}
