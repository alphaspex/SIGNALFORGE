import os
from contextlib import closing

import psycopg2
import psycopg2.extras

_initialized = False


def _init(cur):
    global _initialized
    if _initialized:
        return
    cur.execute("""
        CREATE TABLE IF NOT EXISTS issue_comments (
            id SERIAL PRIMARY KEY,
            issue_id INTEGER NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
            author_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            author_email TEXT DEFAULT '',
            body TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT NOW()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_issue_comments_issue_created ON issue_comments(issue_id, created_at, id)")
    _initialized = True


def _row(row):
    if not row:
        return {}
    out = dict(row)
    ts = out.get("created_at")
    if ts is not None and hasattr(ts, "isoformat"):
        out["created_at"] = ts.isoformat()
    return out


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    cols = "id, issue_id, author_id, author_email, body, created_at"
    with closing(psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=5)) as conn:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                _init(cur)
                if action == "create_comment":
                    cur.execute(
                        f"INSERT INTO issue_comments (issue_id, author_id, author_email, body) VALUES (%s, %s, %s, %s) RETURNING {cols}",
                        (inputs.get("issue_id"), inputs.get("author_id"), inputs.get("author_email") or "", inputs.get("body")),
                    )
                    return _row(cur.fetchone())
                if action == "list_comments_by_issue":
                    cur.execute(
                        f"SELECT {cols} FROM issue_comments WHERE issue_id = %s ORDER BY created_at ASC, id ASC",
                        (inputs.get("issue_id"),),
                    )
                    return {"comments": [_row(r) for r in cur.fetchall()]}
                if action == "get_comment":
                    cur.execute(f"SELECT {cols} FROM issue_comments WHERE id = %s", (inputs.get("id"),))
                    return {"comment": _row(cur.fetchone())}
                if action == "update_comment":
                    cur.execute(
                        f"UPDATE issue_comments SET body = %s WHERE id = %s RETURNING {cols}",
                        (inputs.get("body"), inputs.get("id")),
                    )
                    return {"comment": _row(cur.fetchone())}
                if action == "delete_comment":
                    cur.execute("DELETE FROM issue_comments WHERE id = %s RETURNING id", (inputs.get("id"),))
                    return {"deleted": bool(cur.fetchone()), "id": inputs.get("id")}
                raise ValueError(f"Unknown action: {action}")
