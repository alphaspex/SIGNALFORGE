import os
import psycopg2
from psycopg2.extras import RealDictCursor


def _connect():
    url = os.environ.get("DATABASE_URL", "")
    conn = psycopg2.connect(url, cursor_factory=RealDictCursor)
    with conn.cursor() as cur:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                email text NOT NULL UNIQUE,
                password_hash text NOT NULL,
                display_name text,
                created_at timestamptz DEFAULT now()
            )
        """)
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique_idx ON users(email)")
    conn.commit()
    return conn


def _fmt(row, include_password=False):
    if not row:
        return {}
    out = {
        "id": str(row["id"]) if row.get("id") is not None else None,
        "email": row.get("email"),
        "display_name": row.get("display_name"),
        "created_at": row["created_at"].isoformat() if hasattr(row.get("created_at"), "isoformat") else row.get("created_at"),
    }
    if include_password:
        out["password_hash"] = row.get("password_hash")
    return out


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    conn = _connect()
    try:
        with conn.cursor() as cur:
            if action == "create_user":
                cur.execute(
                    "INSERT INTO users (email, password_hash, display_name) VALUES (%s,%s,%s) "
                    "ON CONFLICT (email) DO NOTHING RETURNING id,email,display_name,created_at",
                    (inputs.get("email"), inputs.get("password_hash"), inputs.get("display_name")),
                )
                row = cur.fetchone()
                if not row:
                    cur.execute("SELECT id,email,display_name,created_at FROM users WHERE email=%s", (inputs.get("email"),))
                    row = cur.fetchone()
                conn.commit()
                return _fmt(row)
            if action == "get_user_by_email":
                cur.execute("SELECT id,email,display_name,password_hash,created_at FROM users WHERE email=%s", (inputs.get("email"),))
                return _fmt(cur.fetchone(), include_password=True)
            if action == "get_user_by_id":
                cur.execute("SELECT id,email,display_name,password_hash,created_at FROM users WHERE id=%s", (inputs.get("id"),))
                return _fmt(cur.fetchone(), include_password=True)
            if action == "update_user":
                cur.execute(
                    "UPDATE users SET display_name=COALESCE(%s,display_name), password_hash=COALESCE(%s,password_hash) "
                    "WHERE id=%s RETURNING id,email,display_name,created_at",
                    (inputs.get("display_name"), inputs.get("password_hash"), inputs.get("id")),
                )
                row = cur.fetchone()
                conn.commit()
                return _fmt(row)
            if action == "delete_user":
                cur.execute("DELETE FROM users WHERE id=%s RETURNING id", (inputs.get("id"),))
                row = cur.fetchone()
                conn.commit()
                return {"deleted": bool(row)}
            return {"error": "unknown action", "action": action}
    finally:
        conn.close()
