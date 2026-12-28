import os
import sqlite3
import json
import math

OUTBOUND_BRIDGES = []
_MEM_CONN = None

def _connect():
    global _MEM_CONN
    path = os.environ.get('DB_FILE', '/tmp/agent-ops/agent_ops.db')
    if path == ':memory:':
        if _MEM_CONN is None:
            _MEM_CONN = sqlite3.connect(path, check_same_thread=False)
            _MEM_CONN.row_factory = sqlite3.Row
        return _MEM_CONN, False
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn, True

def _init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL DEFAULT '', body TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '[]', pinned INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT '')")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_created_at ON notes(created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_notes_pinned ON notes(pinned)")
    conn.commit()

def _row(r):
    if r is None:
        return None
    return {"id": int(r["id"]), "title": r["title"], "body": r["body"], "tags": r["tags"], "pinned": int(r["pinned"]), "created_at": r["created_at"], "updated_at": r["updated_at"]}

def _get(conn, nid):
    r = conn.execute("SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes WHERE id = ?", (nid,)).fetchone()
    return _row(r) if r else None

def _esc(s):
    return str(s).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

def _pinned_ok(v):
    return isinstance(v, int) and not isinstance(v, bool) and v in (0, 1)

def _int_val(v):
    if isinstance(v, bool):
        raise ValueError("bool not int")
    return int(v)

def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        return {"error": "inputs must be a dict"}
    action = inputs.get('action') or (transport.get('action') if isinstance(transport, dict) else None)
    conn = None
    should_close = True
    try:
        conn, should_close = _connect()
        _init(conn)
        if action == "count_notes":
            return {"count": int(conn.execute("SELECT COUNT(*) AS c FROM notes").fetchone()["c"])}
        if action == "list_all":
            rows = conn.execute("SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes ORDER BY id ASC").fetchall()
            return {"items": [_row(r) for r in rows]}
        if action == "clear_all":
            c = int(conn.execute("SELECT COUNT(*) AS c FROM notes").fetchone()["c"])
            conn.execute("DELETE FROM notes")
            conn.commit()
            return {"cleared": c}
        if action == "get_note":
            if inputs.get("id") is None or isinstance(inputs.get("id"), bool) or not isinstance(inputs.get("id"), int):
                return {"error": "id is required"}
            return {"note": _get(conn, inputs.get("id"))}
        if action == "delete_note":
            if inputs.get("id") is None or isinstance(inputs.get("id"), bool) or not isinstance(inputs.get("id"), int):
                return {"error": "id is required"}
            cur = conn.execute("DELETE FROM notes WHERE id = ?", (inputs.get("id"),))
            conn.commit()
            return {"deleted": cur.rowcount > 0}
        if action in ("create_note", "insert_with_id"):
            created_at = inputs.get("created_at")
            if not isinstance(created_at, str):
                return {"error": "created_at is required"}
            updated_at = inputs.get("updated_at") if inputs.get("updated_at") is not None else created_at
            if not isinstance(updated_at, str):
                return {"error": "updated_at must be string"}
            title = inputs.get("title") if inputs.get("title") is not None else ""
            body = inputs.get("body") if inputs.get("body") is not None else ""
            tags = inputs.get("tags") if inputs.get("tags") is not None else "[]"
            pinned = inputs.get("pinned_int") if inputs.get("pinned_int") is not None else 0
            if not _pinned_ok(pinned):
                return {"error": "pinned_int must be 0 or 1"}
            if action == "create_note":
                cur = conn.execute("INSERT INTO notes (title, body, tags, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)", (title, body, tags, int(pinned), created_at, updated_at))
                conn.commit()
                return {"note": _get(conn, cur.lastrowid)}
            nid = inputs.get("id")
            if nid is None or isinstance(nid, bool):
                return {"error": "id is required"}
            conn.execute("INSERT INTO notes (id, title, body, tags, pinned, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)", (nid, title, body, tags, int(pinned), created_at, updated_at))
            conn.commit()
            return {"note": _get(conn, nid)}
        if action == "update_note":
            nid = inputs.get("id")
            if nid is None or isinstance(nid, bool) or not isinstance(nid, int):
                return {"error": "id is required"}
            if _get(conn, nid) is None:
                return {"note": None}
            sets, params = [], []
            for inp, col in (("title", "title"), ("body", "body"), ("tags", "tags"), ("updated_at", "updated_at")):
                if inputs.get(inp) is not None:
                    sets.append(col + " = ?")
                    params.append(inputs.get(inp))
            if inputs.get("pinned_int") is not None:
                if not _pinned_ok(inputs.get("pinned_int")):
                    return {"error": "pinned_int must be 0 or 1"}
                sets.append("pinned = ?")
                params.append(int(inputs.get("pinned_int")))
            if sets:
                params.append(nid)
                conn.execute("UPDATE notes SET " + ", ".join(sets) + " WHERE id = ?", tuple(params))
                conn.commit()
            return {"note": _get(conn, nid)}
        if action == "list_notes":
            try:
                page = _int_val(inputs.get("page")) if inputs.get("page") is not None else 1
                page_size = _int_val(inputs.get("page_size")) if inputs.get("page_size") is not None else 50
            except Exception:
                return {"error": "page/page_size must be int"}
            if page_size <= 0:
                return {"error": "page_size must be positive"}
            if page < 1:
                page = 1
            where, params = [], []
            if inputs.get("q") is not None:
                pat = "%" + _esc(str(inputs.get("q")).lower()) + "%"
                where.append("(LOWER(title) LIKE ? ESCAPE '\\' OR LOWER(body) LIKE ? ESCAPE '\\' OR LOWER(tags) LIKE ? ESCAPE '\\')")
                params.extend([pat, pat, pat])
            if inputs.get("pinned_int") is not None:
                if not _pinned_ok(inputs.get("pinned_int")):
                    return {"error": "pinned_int must be 0 or 1"}
                where.append("pinned = ?")
                params.append(int(inputs.get("pinned_int")))
            sql = "SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes"
            if where:
                sql += " WHERE " + " AND ".join(where)
            sql += " ORDER BY pinned DESC, created_at DESC, id DESC"
            rows = [_row(r) for r in conn.execute(sql, tuple(params)).fetchall()]
            if inputs.get("tag") is not None:
                tag = inputs.get("tag")
                kept = []
                for n in rows:
                    try:
                        parsed = json.loads(n["tags"]) if n["tags"] else []
                    except Exception:
                        parsed = []
                    if isinstance(parsed, list) and tag in parsed:
                        kept.append(n)
                rows = kept
            total = len(rows)
            pages = int(math.ceil(total / page_size)) if total > 0 else 0
            start = (page - 1) * page_size
            return {"items": rows[start:start + page_size], "page": page, "page_size": page_size, "pages": pages, "total": total}
        if action == "search_notes":
            if not isinstance(inputs.get("q"), str):
                return {"error": "q is required"}
            try:
                limit = _int_val(inputs.get("limit")) if inputs.get("limit") is not None else 50
            except Exception:
                return {"error": "limit must be int"}
            if limit < 0:
                return {"error": "limit must be non-negative"}
            pat = "%" + _esc(str(inputs.get("q")).lower()) + "%"
            rows = conn.execute("SELECT id, title, body, tags, pinned, created_at, updated_at FROM notes WHERE (LOWER(title) LIKE ? ESCAPE '\\' OR LOWER(body) LIKE ? ESCAPE '\\' OR LOWER(tags) LIKE ? ESCAPE '\\') ORDER BY pinned DESC, created_at DESC, id DESC LIMIT ?", (pat, pat, pat, limit)).fetchall()
            return {"items": [_row(r) for r in rows]}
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
