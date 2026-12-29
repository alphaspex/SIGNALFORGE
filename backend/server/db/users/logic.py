import datetime
import os
import sqlite3

ALLOWED = ["operations/auth"]

def _conn(url):
    if url:
        import psycopg2
        return psycopg2.connect(url), "%s", True
    c = sqlite3.connect("/tmp/users.db")
    c.row_factory = sqlite3.Row
    return c, "?", False

def _row(r):
    return {"id": r[0], "email": r[1], "password_hash": r[2], "created_at": r[3]}

def handle(inputs, transport):
    inputs = inputs or {}
    action = inputs.get("action")
    if not action and isinstance(transport, dict):
        action = transport.get("action")
    if isinstance(transport, dict):
        caller = transport.get("caller") or transport.get("source") or transport.get("service_key")
        if caller and caller not in ALLOWED:
            raise PermissionError("forbidden caller: " + str(caller))
    url = os.environ.get("DATABASE_URL")
    conn, ph, is_pg = _conn(url)
    try:
        cur = conn.cursor()
        if is_pg:
            cur.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)")
        else:
            cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)")
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        conn.commit()
        if action == "create_user":
            email = inputs["email"]
            pw = inputs["password_hash"]
            now = datetime.datetime.utcnow().isoformat() + "Z"
            cur.execute(f"SELECT id FROM users WHERE email = {ph}", (email,))
            if cur.fetchone():
                raise ValueError("duplicate")
            if is_pg:
                cur.execute(f"INSERT INTO users (email, password_hash, created_at) VALUES ({ph}, {ph}, {ph}) RETURNING id", (email, pw, now))
                nid = cur.fetchone()[0]
            else:
                cur.execute("INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)", (email, pw, now))
                nid = cur.lastrowid
            conn.commit()
            return {"id": nid, "email": email}
        if action == "get_by_email":
            cur.execute(f"SELECT id, email, password_hash, created_at FROM users WHERE email = {ph}", (inputs["email"],))
            r = cur.fetchone()
            return {"found": r is not None, "user": _row(r) if r else None}
        if action == "get_by_id":
            cur.execute(f"SELECT id, email, password_hash, created_at FROM users WHERE id = {ph}", (inputs["id"],))
            r = cur.fetchone()
            return {"found": r is not None, "user": _row(r) if r else None}
        raise ValueError("unknown action: " + str(action))
    finally:
        conn.close()
