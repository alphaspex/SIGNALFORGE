import os
import psycopg2
from psycopg2.extras import RealDictCursor
import bcrypt


def _get_conn():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init_db():
    conn = _get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)
        conn.commit()
    finally:
        conn.close()


def _row_to_output(row):
    return {
        "id": str(row["id"]),
        "email": row["email"],
        "created_at": row["created_at"].isoformat() if row["created_at"] else None,
    }


def handle(inputs, transport):
    action = inputs.get("action") or transport.get("action")
    _init_db()

    if action == "auth_signup":
        email = inputs["email"]
        password = inputs["password"]
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        conn = _get_conn()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id, email, created_at",
                    (email, password_hash),
                )
                row = cur.fetchone()
            conn.commit()
        finally:
            conn.close()
        return _row_to_output(row)

    if action == "auth_login":
        email = inputs["email"]
        password = inputs["password"]
        conn = _get_conn()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, email, password_hash, created_at FROM users WHERE email = %s",
                    (email,),
                )
                row = cur.fetchone()
            conn.commit()
        finally:
            conn.close()
        if not row:
            raise ValueError("Invalid email or password")
        if not bcrypt.checkpw(password.encode("utf-8"), row["password_hash"].encode("utf-8")):
            raise ValueError("Invalid email or password")
        return _row_to_output(row)

    if action == "auth_me":
        user_id = transport.get("user_id")
        if not user_id:
            raise ValueError("Not authenticated")
        conn = _get_conn()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, email, created_at FROM users WHERE id = %s",
                    (user_id,),
                )
                row = cur.fetchone()
            conn.commit()
        finally:
            conn.close()
        if not row:
            raise ValueError("User not found")
        return _row_to_output(row)

    if action == "auth_logout":
        transport.pop("user_id", None)
        return {}

    raise ValueError(f"Unknown action: {action}")
