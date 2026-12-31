import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone

_LOCK = threading.Lock()


def _now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _path():
    return os.environ.get("DATA_FILE_PATH", "./data/clipvault.json")


def _load():
    path = _path()
    data = {"users": [], "snippets": [], "collections": []}
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if raw:
                loaded = json.loads(raw)
                if isinstance(loaded, dict):
                    for k in data:
                        if isinstance(loaded.get(k), list):
                            data[k] = loaded[k]
        except Exception:
            pass
    if not data["snippets"]:
        _seed(data)
        _save(data)
    return data


def _save(data):
    path = _path()
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _demo_user_id(data):
    for u in data.get("users", []):
        if isinstance(u, dict) and u.get("email") == "demo@clipvault.dev" and u.get("id"):
            return u["id"]
    uid = uuid.uuid4().hex
    salt = uuid.uuid4().hex
    pw_hash = hashlib.pbkdf2_hmac("sha256", b"demo1234", salt.encode(), 100000).hex()
    now = _now()
    data["users"].append({
        "id": uid, "email": "demo@clipvault.dev", "name": "Demo User",
        "password_hash": salt + "$" + pw_hash, "created_at": now, "updated_at": now,
    })
    return uid


def _seed(data):
    uid = _demo_user_id(data)
    now = _now()
    samples = [
        ("Hello Python", "python", "print('hello world')", ["python", "starter"], False, "First Python snippet"),
        ("Fetch API Example", "javascript", "fetch('/api/snippets').then(r => r.json()).then(console.log)", ["javascript", "api"], True, "Browser fetch example"),
        ("Select Users SQL", "sql", "SELECT id, email FROM users ORDER BY created_at DESC;", ["sql", "database"], False, "List users query"),
        ("List Files Bash", "bash", "ls -la\nfind . -type f -name '*.py'", ["bash", "shell"], False, "Shell helpers"),
    ]
    for title, lang, code, tags, pinned, notes in samples:
        data["snippets"].append({
            "id": uuid.uuid4().hex, "user_id": uid, "title": title, "language": lang,
            "code": code, "tags": tags, "pinned": pinned, "notes": notes,
            "collection_id": None, "created_at": now, "updated_at": now,
        })


def _find(data, sid):
    for s in data["snippets"]:
        if s.get("id") == sid:
            return s
    return None


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    with _LOCK:
        data = _load()
        if action == "create":
            now = _now()
            snippet = {
                "id": uuid.uuid4().hex,
                "user_id": inputs.get("user_id"),
                "title": inputs.get("title"),
                "language": inputs.get("language"),
                "code": inputs.get("code"),
                "tags": inputs.get("tags") if inputs.get("tags") is not None else [],
                "pinned": inputs.get("pinned") if inputs.get("pinned") is not None else False,
                "notes": inputs.get("notes") if inputs.get("notes") is not None else "",
                "collection_id": inputs.get("collection_id"),
                "created_at": now, "updated_at": now,
            }
            data["snippets"].append(snippet)
            _save(data)
            return {"snippet": dict(snippet)}
        if action == "get":
            s = _find(data, inputs.get("id"))
            if not s:
                return {"snippet": None}
            if inputs.get("user_id") is not None and s.get("user_id") != inputs.get("user_id"):
                return {"snippet": None}
            return {"snippet": dict(s)}
        if action == "list":
            result = [s for s in data["snippets"] if s.get("user_id") == inputs.get("user_id")]
            if inputs.get("language") is not None:
                lang = str(inputs["language"]).lower()
                result = [s for s in result if str(s.get("language", "")).lower() == lang]
            if inputs.get("collection_id") is not None:
                result = [s for s in result if s.get("collection_id") == inputs["collection_id"]]
            if inputs.get("pinned") is not None:
                result = [s for s in result if s.get("pinned") == inputs["pinned"]]
            if inputs.get("tag") is not None:
                result = [s for s in result if inputs["tag"] in (s.get("tags") or [])]
            if inputs.get("search"):
                q = str(inputs["search"]).lower()
                result = [s for s in result if q in str(s.get("title", "")).lower() or q in str(s.get("code", "")).lower() or q in str(s.get("notes", "")).lower()]
            return {"snippets": [dict(s) for s in result]}
        if action == "update":
            s = _find(data, inputs.get("id"))
            if not s:
                return {"snippet": None}
            if inputs.get("user_id") is not None and s.get("user_id") != inputs.get("user_id"):
                return {"snippet": None}
            for field in ("title", "language", "code", "tags", "pinned", "notes", "collection_id"):
                if field in inputs:
                    # collection_id may be explicitly None to unassign; others ignore None
                    if field == "collection_id" or inputs[field] is not None:
                        s[field] = inputs[field]
            s["updated_at"] = _now()
            _save(data)
            return {"snippet": dict(s)}
        if action == "delete":
            s = _find(data, inputs.get("id"))
            if not s:
                return {"success": False}
            if inputs.get("user_id") is not None and s.get("user_id") != inputs.get("user_id"):
                return {"success": False}
            data["snippets"] = [x for x in data["snippets"] if x.get("id") != s["id"]]
            _save(data)
            return {"success": True}
        return {"error": "unknown action"}
