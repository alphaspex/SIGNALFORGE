import datetime
import os
import sqlite3


def _connect():
    url = os.environ.get("DATABASE_URL")
    if url:
        import psycopg2
        return psycopg2.connect(url), "pg"
    conn = sqlite3.connect("/tmp/users.db")
    conn.row_factory = sqlite3.Row
    return conn, "lite"


def _ensure(conn, kind):
    cur = conn.cursor()
    if kind == "pg":
        cur.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)")
    else:
        cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TEXT NOT NULL)")
    conn.commit()
    cur.close()


def _row(d):
    return {"id": d[0], "email": d[1], "password_hash": d[2], "created_at": d[3]}


def handle(inputs, transport):
    inputs = inputs or {}
    action = inputs.get("action")
    if not action and isinstance(transport, dict):
        action = transport.get("action")
    conn, kind = _connect()
    try:
        _ensure(conn, kind)
        ph = "%s" if kind == "pg" else "?"
        cur = conn.cursor()
        if action == "create_user":
            email = inputs["email"]
            pw = inputs["password_hash"]
            now = datetime.datetime.utcnow().isoformat() + "Z"
            cur.execute(f"SELECT id FROM users WHERE email = {ph}", (email,))
            if cur.fetchone():
                raise ValueError("email exists")
            if kind == "pg":
                cur.execute(f"INSERT INTO users (email, password_hash, created_at) VALUES ({ph}, {ph}, {ph}) RETURNING id", (email, pw, now))
                nid = cur.fetchone()[0]
            else:
                cur.execute("INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)", (email, pw, now))
                nid = cur.lastrowid
            conn.commit()
            return {"email": email, "id": nid}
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
