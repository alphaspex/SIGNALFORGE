import os
import sqlite3


def _db_path(transport):
    if isinstance(transport, dict):
        for key in ("db_path", "database_path", "sqlite_path"):
            val = transport.get(key)
            if isinstance(val, str) and val:
                return val
    for key in ("DATABASE_URL", "DB_PATH", "SQLITE_PATH", "DATABASE_PATH", "TITANKRON_DB_PATH"):
        val = os.environ.get(key)
        if val:
            if val.startswith("sqlite:///"):
                return val[len("sqlite:///"):]
            if val.startswith("sqlite://"):
                return val[len("sqlite://"):]
            return val
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base = os.getcwd()
    return os.path.join(base, "agent_profiles.db")


def _connect(transport):
    path = _db_path(transport)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS agent_profiles (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)")
    conn.commit()


def _profile_from_row(row):
    if row is None:
        return None
    return {"id": int(row["id"]), "name": row["name"], "description": row["description"], "created_at": row["created_at"]}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_str(v):
    return isinstance(v, str)


def _get_first(conn):
    cur = conn.execute("SELECT id, name, description, created_at FROM agent_profiles ORDER BY id ASC LIMIT 1")
    row = cur.fetchone()
    return _profile_from_row(row)


def _get_by_id(conn, pid):
    cur = conn.execute("SELECT id, name, description, created_at FROM agent_profiles WHERE id = ?", (pid,))
    row = cur.fetchone()
    return _profile_from_row(row)


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get("action") or inputs.get("action")
    conn = None
    try:
        conn = _connect(transport)
        _ensure_schema(conn)
        if action == "get_profile":
            profile = _get_first(conn)
            return {"profile": profile}
        elif action == "ensure_default":
            created_at = inputs.get("created_at")
            if not _is_str(created_at) or created_at == "":
                return {"error": "invalid_input"}
            try:
                cur = conn.execute("SELECT COUNT(*) AS c FROM agent_profiles")
                count = int(cur.fetchone()["c"])
                if count == 0:
                    conn.execute("INSERT INTO agent_profiles (name, description, created_at) VALUES (?, ?, ?)", ("Agent", "", created_at))
                conn.commit()
            except Exception:
                conn.rollback()
                return {"error": "invalid_input"}
            return {"profile": _get_first(conn)}
        elif action == "create_profile":
            name = inputs.get("name")
            created_at = inputs.get("created_at")
            description = inputs.get("description", "")
            if not _is_str(name) or not _is_str(created_at) or created_at == "" or not _is_str(description):
                return {"error": "invalid_input"}
            try:
                cur = conn.execute("INSERT INTO agent_profiles (name, description, created_at) VALUES (?, ?, ?)", (name, description, created_at))
                new_id = cur.lastrowid
                conn.commit()
            except Exception:
                conn.rollback()
                return {"error": "invalid_input"}
            return {"profile": _get_by_id(conn, new_id)}
        elif action == "update_profile":
            pid = inputs.get("id")
            if not _is_int(pid):
                return {"error": "invalid_input"}
            has_name = "name" in inputs and inputs.get("name") is not None
            has_desc = "description" in inputs and inputs.get("description") is not None
            if has_name and not _is_str(inputs.get("name")):
                return {"error": "invalid_input"}
            if has_desc and not _is_str(inputs.get("description")):
                return {"error": "invalid_input"}
            existing = _get_by_id(conn, pid)
            if existing is None:
                return {"error": "not_found"}
            if not has_name and not has_desc:
                return {"profile": existing}
            set_parts = []
            params = []
            if has_name:
                set_parts.append("name = ?")
                params.append(inputs.get("name"))
            if has_desc:
                set_parts.append("description = ?")
                params.append(inputs.get("description"))
            params.append(pid)
            sql = "UPDATE agent_profiles SET " + ", ".join(set_parts) + " WHERE id = ?"
            try:
                conn.execute(sql, tuple(params))
                conn.commit()
            except Exception:
                conn.rollback()
                return {"error": "invalid_input"}
            return {"profile": _get_by_id(conn, pid)}
        elif action == "list_all":
            cur = conn.execute("SELECT id, name, description, created_at FROM agent_profiles ORDER BY id ASC")
            items = [_profile_from_row(r) for r in cur.fetchall()]
            return {"items": items}
        elif action == "count_profiles":
            cur = conn.execute("SELECT COUNT(*) AS c FROM agent_profiles")
            return {"count": int(cur.fetchone()["c"])}
        elif action == "clear_all":
            try:
                cur = conn.execute("DELETE FROM agent_profiles")
                cleared = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0
                conn.commit()
            except Exception:
                conn.rollback()
                return {"error": "invalid_input"}
            return {"cleared": int(cleared)}
        elif action == "insert_with_id":
            pid = inputs.get("id")
            name = inputs.get("name")
            created_at = inputs.get("created_at")
            description = inputs.get("description", "")
            if not _is_int(pid) or not _is_str(name) or not _is_str(created_at) or created_at == "" or not _is_str(description):
                return {"error": "invalid_input"}
            try:
                conn.execute("INSERT INTO agent_profiles (id, name, description, created_at) VALUES (?, ?, ?, ?)", (pid, name, description, created_at))
                conn.commit()
            except Exception:
                conn.rollback()
                return {"error": "invalid_input"}
            return {"profile": _get_by_id(conn, pid)}
        else:
            return {"error": "unknown_action"}
    except Exception:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        return {"error": "invalid_input"}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
