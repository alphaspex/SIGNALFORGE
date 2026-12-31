import os
import uuid

import psycopg2
import psycopg2.extras

_initialized = False


def _connect():
    return psycopg2.connect(os.environ["DATABASE_URL"])


def _init(cur):
    global _initialized
    if _initialized:
        return
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            display_name TEXT,
            created_at TIMESTAMPTZ DEFAULT now()
        )
    """)
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique ON users (email)")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS email TEXT")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS display_name TEXT")
    cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT now()")
    _initialized = True


def _s(value):
    if value is None:
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def _public(row):
    if not row:
        return {"found": False, "id": None, "email": None, "display_name": None, "created_at": None}
    return {
        "found": True,
        "id": str(row["id"]),
        "email": row.get("email"),
        "display_name": row.get("display_name"),
        "created_at": _s(row.get("created_at")),
    }


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    conn = _connect()
    try:
        with conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                _init(cur)
                if action == "create_user":
                    email = str(inputs["email"]).strip().lower()
                    uid = str(uuid.uuid4())
                    cur.execute(
                        "INSERT INTO users (id, email, password_hash, display_name) VALUES (%s, %s, %s, %s) RETURNING id, email, display_name, created_at",
                        (uid, email, inputs["password_hash"], inputs.get("display_name")),
                    )
                    row = cur.fetchone()
                    return {
                        "id": str(row["id"]),
                        "email": row["email"],
                        "display_name": row.get("display_name") or "",
                        "created_at": _s(row.get("created_at")) or "",
                    }
                if action == "get_user_by_email":
                    email = str(inputs["email"]).strip().lower()
                    cur.execute(
                        "SELECT id, email, password_hash, display_name, created_at FROM users WHERE email = %s",
                        (email,),
                    )
                    row = cur.fetchone()
                    if not row:
                        return {"found": False, "id": None, "email": None, "display_name": None, "created_at": None, "password_hash": None}
                    out = _public(row)
                    out["password_hash"] = row.get("password_hash")
                    return out
                if action == "get_user_by_id":
                    cur.execute(
                        "SELECT id, email, display_name, created_at FROM users WHERE id = %s",
                        (inputs["id"],),
                    )
                    return _public(cur.fetchone())
                if action == "update_user":
                    cur.execute(
                        "UPDATE users SET display_name = %s WHERE id = %s RETURNING id, email, display_name, created_at",
                        (inputs["display_name"], inputs["id"]),
                    )
                    return _public(cur.fetchone())
                if action == "delete_user":
                    cur.execute("DELETE FROM users WHERE id = %s", (inputs["id"],))
                    return {"deleted": cur.rowcount > 0}
                raise ValueError(f"Unknown action: {action}")
    finally:
        conn.close()
