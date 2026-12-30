import os
import uuid
import psycopg2
from psycopg2.extras import RealDictCursor


def _connect():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init_table(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                token_hash TEXT NOT NULL,
                user_id TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT NOW()
            )
        """)
    conn.commit()


def _row_to_session(row):
    return {
        "id": str(row["id"]),
        "token_hash": str(row["token_hash"]),
        "user_id": str(row["user_id"]),
        "expires_at": str(row["expires_at"]),
        "created_at": str(row["created_at"]),
    }


def handle(inputs, transport):
    action = inputs.get("action") or transport.get("action")

    conn = _connect()
    try:
        _init_table(conn)

        if action == "session_create":
            token_hash = inputs["token_hash"]
            user_id = inputs["user_id"]
            expires_at = inputs["expires_at"]
            session_id = str(uuid.uuid4())
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    """
                    INSERT INTO sessions (id, token_hash, user_id, expires_at, created_at)
                    VALUES (%s, %s, %s, %s, NOW())
                    RETURNING id, token_hash, user_id, expires_at, created_at
                    """,
                    (session_id, token_hash, user_id, expires_at),
                )
                row = cur.fetchone()
            conn.commit()
            return _row_to_session(row)

        elif action == "session_delete":
            session_id = inputs["id"]
            with conn.cursor() as cur:
                cur.execute("DELETE FROM sessions WHERE id = %s RETURNING id", (session_id,))
                deleted = cur.fetchone() is not None
            conn.commit()
            return {"deleted": bool(deleted), "id": session_id}

        elif action == "session_get_by_token":
            token_hash = inputs["token_hash"]
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, token_hash, user_id, expires_at, created_at FROM sessions WHERE token_hash = %s",
                    (token_hash,),
                )
                row = cur.fetchone()
            if row is None:
                return None
            return _row_to_session(row)

        else:
            raise ValueError("Unknown action: %s" % action)

    finally:
        conn.close()
