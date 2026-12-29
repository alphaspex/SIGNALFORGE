import os
from datetime import datetime

COLS = ["id", "email", "password_hash", "first_name", "last_name", "age", "nickname", "profile_completed", "created_at", "updated_at"]
COLS_SQL = ",".join(COLS)
SCHEMA = "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, first_name TEXT, last_name TEXT, age INTEGER, nickname TEXT, profile_completed BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"


def _not_found_user():
    return {"id": None, "email": None, "password_hash": None, "first_name": None, "last_name": None, "age": None, "nickname": None, "profile_completed": False, "created_at": None, "updated_at": None}


def _ts(v):
    if v is None:
        return None
    return v.isoformat() if hasattr(v, "isoformat") else str(v)


def _bool(v):
    if isinstance(v, str):
        return v.strip().lower() in ("true", "t", "1", "yes", "y")
    return bool(v) if v is not None else False


def _row_to_user(row):
    if not row:
        return _not_found_user()
    if isinstance(row, dict):
        g = row.get
    else:
        g = lambda k, d=None: row[COLS.index(k)] if COLS.index(k) < len(row) else d
    return {
        "id": int(g("id")) if g("id") is not None else None,
        "email": str(g("email")) if g("email") is not None else None,
        "password_hash": str(g("password_hash")) if g("password_hash") is not None else None,
        "first_name": str(g("first_name")) if g("first_name") is not None else None,
        "last_name": str(g("last_name")) if g("last_name") is not None else None,
        "age": int(g("age")) if g("age") is not None else None,
        "nickname": str(g("nickname")) if g("nickname") is not None else None,
        "profile_completed": _bool(g("profile_completed")),
        "created_at": _ts(g("created_at")),
        "updated_at": _ts(g("updated_at")),
    }


def _connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL not set")
    try:
        import psycopg
    except ImportError:
        import psycopg2 as psycopg
    return psycopg.connect(url)


def _cursor(conn):
    try:
        from psycopg.rows import dict_row
        return conn.cursor(row_factory=dict_row)
    except Exception:
        pass
    try:
        import psycopg2.extras
        return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    except Exception:
        return conn.cursor()


def _action(inputs, transport):
    if isinstance(inputs, dict) and inputs.get("action"):
        return inputs["action"]
    if isinstance(transport, dict):
        return transport.get("action") or transport.get("route") or transport.get("operation")
    if isinstance(transport, str):
        return transport
    return None


def _is_unique(e):
    s = (type(e).__name__ + " " + str(e)).lower()
    return "unique" in s or "duplicate" in s or "integrityerror" in s or "uniqueviolation" in s


def handle(inputs, transport=None):
    inputs = inputs or {}
    action = _action(inputs, transport)
    if not action:
        raise ValueError("missing_action")
    conn = _connect()
    try:
        cur = _cursor(conn)
        cur.execute(SCHEMA)
        conn.commit()
        if action == "create_user":
            try:
                cur.execute("INSERT INTO users (email,password_hash,first_name,last_name,age,nickname,profile_completed) VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING *", (inputs.get("email"), inputs.get("password_hash"), inputs.get("first_name"), inputs.get("last_name"), inputs.get("age"), inputs.get("nickname"), _bool(inputs.get("profile_completed", False))))
            except Exception as e:
                conn.rollback()
                if _is_unique(e):
                    return _not_found_user()
                raise
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row)
        if action == "get_user_by_email":
            cur.execute(f"SELECT {COLS_SQL} FROM users WHERE email=%s", (inputs.get("email"),))
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row) if row else _not_found_user()
        if action == "get_user_by_id":
            cur.execute(f"SELECT {COLS_SQL} FROM users WHERE id=%s", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row) if row else _not_found_user()
        if action == "update_profile":
            cur.execute("UPDATE users SET first_name=COALESCE(%s,first_name), last_name=COALESCE(%s,last_name), age=COALESCE(%s,age), nickname=COALESCE(%s,nickname), profile_completed=COALESCE(%s,profile_completed), updated_at=NOW() WHERE id=%s RETURNING *", (inputs.get("first_name"), inputs.get("last_name"), inputs.get("age"), inputs.get("nickname"), inputs.get("profile_completed"), inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row) if row else _not_found_user()
        if action == "update_password_hash":
            cur.execute("UPDATE users SET password_hash=%s, updated_at=NOW() WHERE id=%s RETURNING *", (inputs.get("password_hash"), inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            if not row:
                return {"email": None, "id": None, "password_hash": None, "profile_completed": False, "updated_at": None}
            u = _row_to_user(row)
            return {"email": u["email"], "id": u["id"], "password_hash": u["password_hash"], "profile_completed": u["profile_completed"], "updated_at": u["updated_at"]}
        if action == "delete_user":
            cur.execute("DELETE FROM users WHERE id=%s RETURNING id", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            return {"deleted": bool(row), "id": int(inputs.get("id") or 0)}
        raise ValueError(f"unknown_action:{action}")
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass
