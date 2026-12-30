import os
import uuid
from datetime import datetime, timezone

import psycopg2
from psycopg2.extras import RealDictCursor


def _conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init():
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS issue_comments (
                    id VARCHAR PRIMARY KEY,
                    issue_id VARCHAR NOT NULL,
                    user_id VARCHAR NOT NULL,
                    body TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL
                )
            """)


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def handle(inputs, transport):
    _init()
    action = inputs.get("action") or transport.get("action")

    if action == "create_issue_comment":
        comment_id = str(uuid.uuid4())
        created_at = _now_iso()
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "INSERT INTO issue_comments (id, issue_id, user_id, body, created_at) "
                    "VALUES (%s, %s, %s, %s, %s) RETURNING *",
                    (comment_id, inputs["issue_id"], inputs["user_id"], inputs["body"], created_at),
                )
                row = cur.fetchone()
        return {
            "id": row["id"],
            "issue_id": row["issue_id"],
            "user_id": row["user_id"],
            "body": row["body"],
            "created_at": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
        }

    if action == "get_issue_comment":
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM issue_comments WHERE id = %s", (inputs["id"],))
                row = cur.fetchone()
        if not row:
            return {"id": inputs["id"], "issue_id": "", "user_id": "", "body": "", "created_at": ""}
        return {
            "id": row["id"],
            "issue_id": row["issue_id"],
            "user_id": row["user_id"],
            "body": row["body"],
            "created_at": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
        }

    if action == "list_issue_comments":
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM issue_comments WHERE issue_id = %s ORDER BY created_at ASC", (inputs["issue_id"],))
                rows = cur.fetchall()
        comments = []
        for row in rows:
            comments.append({
                "id": row["id"],
                "issue_id": row["issue_id"],
                "user_id": row["user_id"],
                "body": row["body"],
                "created_at": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
            })
        return {"comments": comments}

    if action == "update_issue_comment":
        with _conn() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "UPDATE issue_comments SET body = %s WHERE id = %s RETURNING *",
                    (inputs["body"], inputs["id"]),
                )
                row = cur.fetchone()
        if not row:
            return {"id": inputs["id"], "issue_id": "", "user_id": "", "body": inputs["body"], "created_at": ""}
        return {
            "id": row["id"],
            "issue_id": row["issue_id"],
            "user_id": row["user_id"],
            "body": row["body"],
            "created_at": row["created_at"].isoformat() if hasattr(row["created_at"], "isoformat") else str(row["created_at"]),
        }

    if action == "delete_issue_comment":
        with _conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM issue_comments WHERE id = %s RETURNING id", (inputs["id"],))
                deleted = cur.fetchone()
        return {"ok": deleted is not None}

    return {"error": "unknown_action"}
