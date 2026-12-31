import os
import uuid

import psycopg2
import psycopg2.extras


def _init(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id TEXT PRIMARY KEY,
            issue_id TEXT NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
            author_id TEXT,
            body TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now(),
            updated_at TIMESTAMPTZ DEFAULT now()
        )
    """)
    cur.execute("ALTER TABLE comments ADD COLUMN IF NOT EXISTS author_id TEXT")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comments_issue_id_created_at ON comments(issue_id, created_at)")


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    conn = psycopg2.connect(os.environ["DATABASE_URL"], cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        cur = conn.cursor()
        _init(cur)
        if action == "create_comment":
            author_id = inputs.get("author_id") or inputs.get("author_id?")
            cur.execute(
                "INSERT INTO comments (id, issue_id, author_id, body) VALUES (%s,%s,%s,%s) RETURNING *",
                (str(uuid.uuid4()), inputs.get("issue_id"), author_id, inputs.get("body")),
            )
            row = cur.fetchone()
            conn.commit()
            return {"comment": dict(row) if row else {}}
        if action == "get_comment":
            cur.execute("SELECT * FROM comments WHERE id=%s", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            return {"comment": dict(row) if row else {}}
        if action == "list_comments":
            limit = inputs.get("limit") or 100
            offset = inputs.get("offset") or 0
            try:
                limit = max(1, int(limit))
            except Exception:
                limit = 100
            try:
                offset = max(0, int(offset))
            except Exception:
                offset = 0
            cur.execute(
                "SELECT * FROM comments WHERE issue_id=%s ORDER BY created_at ASC LIMIT %s OFFSET %s",
                (inputs.get("issue_id"), limit, offset),
            )
            rows = cur.fetchall()
            conn.commit()
            return {"comments": [dict(r) for r in rows]}
        if action == "update_comment":
            cur.execute(
                "UPDATE comments SET body=%s, updated_at=now() WHERE id=%s RETURNING *",
                (inputs.get("body"), inputs.get("id")),
            )
            row = cur.fetchone()
            conn.commit()
            return {"comment": dict(row) if row else {}}
        if action == "delete_comment":
            cur.execute("DELETE FROM comments WHERE id=%s", (inputs.get("id"),))
            success = cur.rowcount > 0
            conn.commit()
            return {"success": bool(success)}
        conn.commit()
        return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
