import os
import psycopg2
import psycopg2.extras

_ready = False

def _conn():
    return psycopg2.connect(os.environ.get('DATABASE_URL', ''), cursor_factory=psycopg2.extras.RealDictCursor)

def _init(cur):
    global _ready
    if _ready:
        return
    cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    cur.execute("SELECT to_regclass('public.users') AS t")
    has_users = cur.fetchone()['t'] is not None
    if has_users:
        cur.execute("""CREATE TABLE IF NOT EXISTS sessions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE,
            expires_at TIMESTAMPTZ NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
    else:
        cur.execute("""CREATE TABLE IF NOT EXISTS sessions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL,
            token_hash TEXT NOT NULL UNIQUE,
            expires_at TIMESTAMPTZ NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_sessions_token_hash ON sessions(token_hash)")
    _ready = True

def _fmt(v):
    if v is None:
        return None
    return v.isoformat() if hasattr(v, 'isoformat') else str(v)

def _row(r):
    if not r:
        return None
    return {"id": str(r["id"]), "user_id": str(r["user_id"]), "token_hash": r["token_hash"],
            "expires_at": _fmt(r["expires_at"]), "created_at": _fmt(r["created_at"])}

def _found(r):
    if not r:
        return {"found": False}
    out = _row(r)
    out["found"] = True
    return out

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get('action') or transport.get('action')
    conn = _conn()
    try:
        cur = conn.cursor()
        _init(cur)
        if action == 'create_session':
            cur.execute("INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (%s,%s,%s) RETURNING *",
                        (inputs['user_id'], inputs['token_hash'], inputs['expires_at']))
            row = cur.fetchone()
            conn.commit()
            return _row(row)
        elif action == 'get_session_by_token_hash':
            cur.execute("SELECT * FROM sessions WHERE token_hash=%s", (inputs['token_hash'],))
            return _found(cur.fetchone())
        elif action == 'get_session_by_id':
            cur.execute("SELECT * FROM sessions WHERE id=%s", (inputs['id'],))
            return _found(cur.fetchone())
        elif action == 'delete_session_by_token_hash':
            cur.execute("DELETE FROM sessions WHERE token_hash=%s", (inputs['token_hash'],))
            n = cur.rowcount
            conn.commit()
            return {"deleted": n > 0, "count": n}
        elif action == 'delete_sessions_by_user_id':
            cur.execute("DELETE FROM sessions WHERE user_id=%s", (inputs['user_id'],))
            n = cur.rowcount
            conn.commit()
            return {"deleted": n > 0, "count": n}
        elif action == 'list_sessions_by_user_id':
            cur.execute("SELECT * FROM sessions WHERE user_id=%s ORDER BY created_at DESC", (inputs['user_id'],))
            rows = [_row(r) for r in cur.fetchall()]
            return {"sessions": rows, "count": len(rows)}
        else:
            return {"error": f"unknown action: {action}"}
    finally:
        conn.close()
