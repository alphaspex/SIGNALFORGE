import os
import sqlite3
from datetime import datetime, timezone


def _db_path():
    return os.environ.get('DB_PATH') or 'comments.db'


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _init_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS comments(id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL, user_id INTEGER NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_comments_task_id ON comments(task_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_comments_created_at_id ON comments(created_at, id)")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _row_to_comment(row):
    if row is None:
        return None
    return {
        "id": row["id"],
        "task_id": row["task_id"],
        "user_id": row["user_id"],
        "body": row["body"],
        "created_at": row["created_at"],
    }


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    conn = None
    try:
        conn = _connect()
        with conn:
            _init_schema(conn)
            if action == 'init_table':
                return {}
            elif action == 'create_comment':
                task_id = inputs.get('task_id')
                user_id = inputs.get('user_id')
                body = inputs.get('body')
                created_at = inputs.get('created_at')
                if not _is_int(task_id):
                    return {"id": 0, "comment": None, "error": "task_id must be int"}
                if not _is_int(user_id):
                    return {"id": 0, "comment": None, "error": "user_id must be int"}
                if not isinstance(body, str) or not body.strip():
                    return {"id": 0, "comment": None, "error": "body must be non-empty string"}
                if created_at is None or (isinstance(created_at, str) and not created_at.strip()):
                    created_at = datetime.now(timezone.utc).isoformat()
                elif not isinstance(created_at, str):
                    return {"id": 0, "comment": None, "error": "created_at must be string"}
                cursor = conn.execute("INSERT INTO comments(task_id, user_id, body, created_at) VALUES (?, ?, ?, ?)", (task_id, user_id, body, created_at))
                new_id = cursor.lastrowid
                row = conn.execute("SELECT id, task_id, user_id, body, created_at FROM comments WHERE id = ?", (new_id,)).fetchone()
                return {"id": new_id, "comment": _row_to_comment(row)}
            elif action == 'list_comments_by_task':
                task_id = inputs.get('task_id')
                if not _is_int(task_id):
                    return {"comments": []}
                rows = conn.execute("SELECT id, task_id, user_id, body, created_at FROM comments WHERE task_id = ? ORDER BY created_at ASC, id ASC", (task_id,)).fetchall()
                return {"comments": [_row_to_comment(row) for row in rows]}
            elif action == 'delete_comments_by_task':
                task_id = inputs.get('task_id')
                if not _is_int(task_id):
                    return {"deleted": 0}
                cursor = conn.execute("DELETE FROM comments WHERE task_id = ?", (task_id,))
                return {"deleted": cursor.rowcount if cursor.rowcount and cursor.rowcount > 0 else 0}
            elif action == 'get_comment_by_id':
                comment_id = inputs.get('id')
                if not _is_int(comment_id):
                    return {"found": False, "comment": None}
                row = conn.execute("SELECT id, task_id, user_id, body, created_at FROM comments WHERE id = ?", (comment_id,)).fetchone()
                if row is None:
                    return {"found": False, "comment": None}
                return {"found": True, "comment": _row_to_comment(row)}
            else:
                return {"error": "unknown action"}
    except Exception as exc:
        return {"error": str(exc)}
    finally:
        if conn is not None:
            conn.close()
