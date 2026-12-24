import os
import sqlite3


def _db_path():
    return os.environ.get('DB_PATH') or os.environ.get('DATABASE_URL') or 'projects.db'


def _connect():
    path = _db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_projects_created_at ON projects(created_at, id)")
    conn.commit()


def _row_to_dict(row):
    if row is None:
        return None
    return {"id": row["id"], "name": row["name"], "created_at": row["created_at"]}


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action') or 'init_table'
    conn = _connect()
    try:
        _init_schema(conn)
        cursor = conn.cursor()
        if action == 'init_table':
            return {"success": True, "table": "projects", "created": True}
        elif action in ('create_project', 'create'):
            name = inputs.get('name')
            if name is None or str(name).strip() == '':
                return {"success": False, "error": "name is required", "project": None}
            cursor.execute("INSERT INTO projects (name) VALUES (?)", (name,))
            conn.commit()
            new_id = cursor.lastrowid
            cursor.execute("SELECT id, name, created_at FROM projects WHERE id = ?", (new_id,))
            row = cursor.fetchone()
            project = _row_to_dict(row)
            return {"success": True, "id": new_id, "project": project, "row": project}
        elif action in ('get_by_id', 'get'):
            pid = inputs.get('id')
            if pid is None:
                return {"success": False, "error": "id is required", "project": None}
            cursor.execute("SELECT id, name, created_at FROM projects WHERE id = ?", (pid,))
            project = _row_to_dict(cursor.fetchone())
            return {"success": True, "project": project, "row": project}
        elif action in ('list_all', 'list'):
            cursor.execute("SELECT id, name, created_at FROM projects ORDER BY id ASC, created_at ASC", ())
            projects = [_row_to_dict(r) for r in cursor.fetchall()]
            return {"success": True, "projects": projects, "rows": projects}
        elif action == 'get_many_by_ids':
            ids = inputs.get('ids') or []
            if not ids:
                return {"success": True, "projects": [], "rows": []}
            placeholders = ",".join(["?"] * len(ids))
            sql = "SELECT id, name, created_at FROM projects WHERE id IN (" + placeholders + ") ORDER BY id ASC, created_at ASC"
            cursor.execute(sql, tuple(ids))
            projects = [_row_to_dict(r) for r in cursor.fetchall()]
            return {"success": True, "projects": projects, "rows": projects}
        elif action in ('delete_project', 'delete'):
            pid = inputs.get('id')
            if pid is None:
                return {"success": False, "error": "id is required", "deleted": False}
            cursor.execute("DELETE FROM projects WHERE id = ?", (pid,))
            conn.commit()
            deleted = cursor.rowcount > 0
            return {"success": True, "deleted": deleted, "id": pid}
        else:
            return {"success": False, "error": "unknown action: " + str(action)}
    except Exception as exc:
        try:
            conn.rollback()
        except Exception:
            pass
        return {"success": False, "error": str(exc)}
    finally:
        conn.close()
