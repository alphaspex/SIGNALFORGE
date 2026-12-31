import os
import psycopg2
import psycopg2.extras


def _connect():
    url = os.environ.get("DATABASE_URL", "")
    return psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)


def _init(cur):
    cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    cur.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            issue_id uuid NOT NULL REFERENCES issues(id) ON DELETE CASCADE,
            author_id uuid REFERENCES users(id),
            author_email text,
            body text NOT NULL,
            created_at timestamptz DEFAULT now(),
            updated_at timestamptz DEFAULT now()
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comments_issue_id ON comments(issue_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_comments_created_at ON comments(created_at)")


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    conn = _connect()
    try:
        cur = conn.cursor()
        _init(cur)
        conn.commit()

        if action == "create_comment":
            cur.execute(
                "INSERT INTO comments (issue_id, body, author_id, author_email) VALUES (%s,%s,%s,%s) RETURNING *",
                (inputs.get("issue_id"), inputs.get("body"), inputs.get("author_id") or None, inputs.get("author_email") or None),
            )
            row = cur.fetchone()
            conn.commit()
            return {"comment": dict(row) if row else {}}

        if action == "list_comments":
            cur.execute(
                "SELECT * FROM comments WHERE issue_id=%s ORDER BY created_at ASC",
                (inputs.get("issue_id"),),
            )
            rows = [dict(r) for r in cur.fetchall()]
            return {"comments": rows, "count": len(rows)}

        if action == "update_comment":
            cid = inputs.get("id")
            body = inputs.get("body")
            if body is not None:
                cur.execute(
                    "UPDATE comments SET body=%s, updated_at=now() WHERE id=%s RETURNING *",
                    (body, cid),
                )
            else:
                cur.execute(
                    "UPDATE comments SET updated_at=now() WHERE id=%s RETURNING *",
                    (cid,),
                )
            row = cur.fetchone()
            conn.commit()
            return {"comment": dict(row) if row else {}}

        if action == "delete_comment":
            cur.execute("DELETE FROM comments WHERE id=%s", (inputs.get("id"),))
            success = cur.rowcount > 0
            conn.commit()
            return {"success": bool(success)}

        return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
