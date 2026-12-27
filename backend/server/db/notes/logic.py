import os
import sqlite3
import json
import math

OUTBOUND_BRIDGES = []

_MEM_CONN = None

def _db_path():
    for key in ("DATABASE_PATH", "DB_PATH", "SQLITE_PATH", "NOTES_DB_PATH", "DB_FILE"):
        v = os.environ.get(key)
        if v:
            return v
    url = os.environ.get("DATABASE_URL") or os.environ.get("DB_URL")
    if url:
        if url.startswith("sqlite:///"):
            return url[len("sqlite:///"):]
        if url.startswith("sqlite://"):
            return url[len("sqlite://"):]
        if url.startswith("sqlite:"):
            return url[len("sqlite:"):]
        return url
    return os.environ.get("NOTES_DB", "notes.db")

def _connect():
    global _MEM_CONN
    path = _db_path()
    if path == ":memory:":
        if _MEM_CONN is None:
            _MEM_CONN = sqlite3.connect(path, check_same_thread=False)
            _MEM_CONN.row_factory = sqlite3.Row
        return _MEM_CONN, False
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn, True

def _init_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '[]', pinned INTEGER NOT NULL DEFAULT 0 CHECK (pinned IN (0,1)), created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_pinned_updated ON notes(pinned DESC, updated_at DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_updated_at ON notes(updated_at DESC)")
    conn.commit()

def _row_to_note(row):
    if row is None:
        return None
    return {
        "id": int(row["id"]),
        "title": row["title"],
        "body": row["body"],
        "tags": row["tags"],
        "pinned": int(row["pinned"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }

def _get_by_id(conn, note_id):
    cur = conn.execute("SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes WHERE id = ?", (note_id,))
    row = cur.fetchone()
    return _row_to_note(row) if row else None

def _escape_like(s):
    return str(s).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def _is_valid_pinned(v):
    if isinstance(v, bool):
        return int(v) in (0, 1)
    return isinstance(v, int) and v in (0, 1)

def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        return {"error": "inputs must be a dict"}
    action = inputs.get("action")
    if not action and isinstance(transport, dict):
        action = transport.get("action")
    conn = None
    should_close = True
    try:
        conn, should_close = _connect()
        _init_schema(conn)
        if action == "create_note":
            title = inputs.get("title")
            if title is None:
                return {"error": "title is required"}
            created_at = inputs.get("created_at")
            if created_at is None:
                return {"error": "created_at is required"}
            updated_at = inputs.get("updated_at") if isinstance(inputs.get("updated_at"), str) and inputs.get("updated_at") else created_at
            body = inputs.get("body") if inputs.get("body") is not None else ""
            tags_json = inputs.get("tags_json") if inputs.get("tags_json") is not None else "[]"
            pinned_int = inputs.get("pinned_int") if inputs.get("pinned_int") is not None else 0
            if not _is_valid_pinned(pinned_int):
                return {"error": "pinned_int must be 0 or 1"}
            pinned_int = int(pinned_int)
            cur = conn.execute("INSERT INTO notes (title, body, tags, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)", (title, body, tags_json, pinned_int, created_at, updated_at))
            conn.commit()
            note = _get_by_id(conn, cur.lastrowid)
            return {"note": note}
        elif action == "get_note":
            note_id = inputs.get("id")
            if note_id is None:
                return {"error": "id is required"}
            return {"note": _get_by_id(conn, note_id)}
        elif action == "update_note":
            note_id = inputs.get("id")
            if note_id is None:
                return {"error": "id is required"}
            # updated_at optional; preserve existing unless supplied
            existing = _get_by_id(conn, note_id)
            if existing is None:
                return {"note": None}
            sets = []
            params = []
            if inputs.get("title") is not None:
                sets.append("title = ?")
                params.append(inputs.get("title"))
            if inputs.get("body") is not None:
                sets.append("body = ?")
                params.append(inputs.get("body"))
            if inputs.get("tags_json") is not None:
                sets.append("tags = ?")
                params.append(inputs.get("tags_json"))
            if inputs.get("pinned_int") is not None:
                if not _is_valid_pinned(inputs.get("pinned_int")):
                    return {"error": "pinned_int must be 0 or 1"}
                sets.append("pinned = ?")
                params.append(int(inputs.get("pinned_int")))
            _upd = inputs.get("updated_at")
            if isinstance(_upd, str) and _upd:
                sets.append("updated_at = ?")
                params.append(_upd)
            if sets:
                params.append(note_id)
                sql = "UPDATE notes SET " + ", ".join(sets) + " WHERE id = ?"
                conn.execute(sql, tuple(params))
                conn.commit()
            return {"note": _get_by_id(conn, note_id)}
        elif action == "delete_note":
            note_id = inputs.get("id")
            if note_id is None:
                return {"error": "id is required"}
            cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
            conn.commit()
            return {"deleted": cur.rowcount > 0}
        elif action == "count_notes":
            cur = conn.execute("SELECT COUNT(*) AS c FROM notes")
            row = cur.fetchone()
            return {"count": int(row["c"])}
        elif action == "list_notes":
            page = inputs.get("page")
            if page is None:
                return {"error": "page is required"}
            try:
                page = int(page)
            except Exception:
                return {"error": "page must be int"}
            page_size = inputs.get("page_size") if inputs.get("page_size") is not None else 50
            try:
                page_size = int(page_size)
            except Exception:
                return {"error": "page_size must be int"}
            if page_size <= 0:
                return {"error": "page_size must be positive"}
            if page < 1:
                page = 1
            q = inputs.get("q")
            tag = inputs.get("tag")
            pinned_int = inputs.get("pinned_int")
            where = []
            params = []
            if q is not None:
                pattern = "%" + _escape_like(str(q).lower()) + "%"
                where.append("(LOWER(title) LIKE ? ESCAPE '\\' OR LOWER(body) LIKE ? ESCAPE '\\' OR LOWER(tags) LIKE ? ESCAPE '\\')")
                params.extend([pattern, pattern, pattern])
            if pinned_int is not None:
                if not _is_valid_pinned(pinned_int):
                    return {"error": "pinned_int must be 0 or 1"}
                where.append("pinned = ?")
                params.append(int(pinned_int))
            sql = "SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes"
            if where:
                sql += " WHERE " + " AND ".join(where)
            sql += " ORDER BY pinned DESC, updated_at DESC, id DESC"
            cur = conn.execute(sql, tuple(params))
            rows = [_row_to_note(r) for r in cur.fetchall()]
            if tag is not None:
                filtered = []
                for n in rows:
                    try:
                        parsed = json.loads(n["tags"]) if n["tags"] else []
                    except Exception:
                        parsed = []
                    if isinstance(parsed, list) and tag in parsed:
                        filtered.append(n)
                rows = filtered
            total = len(rows)
            pages = int(math.ceil(total / page_size)) if total > 0 else 0
            start = (page - 1) * page_size
            end = start + page_size
            items = rows[start:end]
            return {"items": items, "total": total, "page": page, "page_size": page_size, "pages": pages}
        elif action == "search_notes":
            q = inputs.get("q")
            if q is None:
                return {"error": "q is required"}
            limit = inputs.get("limit") if inputs.get("limit") is not None else 50
            try:
                limit = int(limit)
            except Exception:
                return {"error": "limit must be int"}
            pattern = "%" + _escape_like(str(q).lower()) + "%"
            cur = conn.execute("SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes WHERE (LOWER(title) LIKE ? ESCAPE '\\' OR LOWER(body) LIKE ? ESCAPE '\\' OR LOWER(tags) LIKE ? ESCAPE '\\') ORDER BY pinned DESC, updated_at DESC, id DESC LIMIT ?", (pattern, pattern, pattern, limit))
            items = [_row_to_note(r) for r in cur.fetchall()]
            return {"items": items}
        elif action == "list_all":
            cur = conn.execute("SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes ORDER BY id ASC")
            items = [_row_to_note(r) for r in cur.fetchall()]
            return {"items": items}
        elif action == "clear_all":
            cur = conn.execute("SELECT COUNT(*) AS c FROM notes")
            count = int(cur.fetchone()["c"])
            conn.execute("DELETE FROM notes")
            conn.commit()
            return {"cleared": count}
        elif action == "insert_with_id":
            note_id = inputs.get("id")
            if note_id is None:
                return {"error": "id is required"}
            title = inputs.get("title")
            if title is None:
                return {"error": "title is required"}
            body = inputs.get("body")
            if body is None:
                return {"error": "body is required"}
            tags_json = inputs.get("tags_json")
            if tags_json is None:
                return {"error": "tags_json is required"}
            pinned_int = inputs.get("pinned_int")
            if pinned_int is None:
                return {"error": "pinned_int is required"}
            if not _is_valid_pinned(pinned_int):
                return {"error": "pinned_int must be 0 or 1"}
            created_at = inputs.get("created_at")
            if created_at is None:
                return {"error": "created_at is required"}
            updated_at = inputs.get("updated_at") if isinstance(inputs.get("updated_at"), str) and inputs.get("updated_at") else created_at
            conn.execute("INSERT INTO notes (id, title, body, tags, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (note_id, title, body, tags_json, int(pinned_int), created_at, updated_at))
            conn.commit()
            return {"note": _get_by_id(conn, note_id)}
        else:
            return {"error": "unknown action: " + str(action)}
    except Exception as e:
        try:
            if conn is not None:
                conn.rollback()
        except Exception:
            pass
        return {"error": str(e)}
    finally:
        if conn is not None and should_close:
            try:
                conn.close()
            except Exception:
                pass
