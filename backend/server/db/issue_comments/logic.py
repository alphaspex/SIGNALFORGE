import os
import psycopg2
import psycopg2.extras


def _conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init(cur):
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
    cur.execute("CREATE INDEX IF NOT EXISTS idx_issue_comments_issue_created ON issue_comments(issue_id, created_at)")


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
    conn = _conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _init(cur)
            if action == "create_comment":
                cur.execute(
                    "INSERT INTO issue_comments (issue_id, author_id, author_email, body) "
                    "VALUES (%s, %s, %s, %s) RETURNING id, issue_id, author_id, author_email, body, created_at",
                    (inputs.get("issue_id"), inputs.get("author_id"), inputs.get("author_email") or "", inputs.get("body")),
                )
                row = cur.fetchone()
                conn.commit()
                return _row(row)
            if action == "list_comments_by_issue":
                cur.execute(
                    "SELECT id, issue_id, author_id, author_email, body, created_at FROM issue_comments "
                    "WHERE issue_id = %s ORDER BY created_at ASC, id ASC",
                    (inputs.get("issue_id"),),
                )
                rows = cur.fetchall()
                conn.commit()
                return {"comments": [_row(r) for r in rows]}
            if action == "get_comment":
                cur.execute(
                    "SELECT id, issue_id, author_id, author_email, body, created_at FROM issue_comments WHERE id = %s",
                    (inputs.get("id"),),
                )
                row = cur.fetchone()
                conn.commit()
                return {"comment": _row(row)}
            if action == "update_comment":
                cur.execute(
                    "UPDATE issue_comments SET body = %s WHERE id = %s "
                    "RETURNING id, issue_id, author_id, author_email, body, created_at",
                    (inputs.get("body"), inputs.get("id")),
                )
                row = cur.fetchone()
                conn.commit()
                return {"comment": _row(row)}
            if action == "delete_comment":
                cur.execute("DELETE FROM issue_comments WHERE id = %s RETURNING id", (inputs.get("id"),))
                row = cur.fetchone()
                conn.commit()
                return {"deleted": bool(row), "id": inputs.get("id")}
            raise ValueError(f"Unknown action: {action}")
    finally:
        conn.close()
