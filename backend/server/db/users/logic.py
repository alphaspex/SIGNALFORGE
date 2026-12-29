import os
from datetime import datetime, timezone

COLS = ["id", "email", "password_hash", "first_name", "last_name", "age", "nickname", "profile_completed", "created_at", "updated_at"]
SCHEMA = "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, first_name TEXT, last_name TEXT, age INTEGER, nickname TEXT, profile_completed BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
RETURNING = "id, email, password_hash, first_name, last_name, age, nickname, profile_completed, COALESCE(created_at, updated_at, NOW()) AS created_at, COALESCE(updated_at, created_at, NOW()) AS updated_at"


def _ts(v):
    if v is None:
        return datetime.now(timezone.utc).isoformat()
    if isinstance(v, datetime):
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        return v.isoformat()
    if hasattr(v, "isoformat"):
        try:
            return v.isoformat()
        except Exception:
            pass
    s = str(v)
    return s if s.strip() else datetime.now(timezone.utc).isoformat()


def _bool(v):
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip().lower() in ("true", "t", "1", "yes", "y")
    return bool(v)


def _get(row, key):
    if isinstance(row, dict):
        return row.get(key)
    i = COLS.index(key)
    return row[i] if i < len(row) else None


def _row_to_user(row):
    if not row:
        raise LookupError("user_not_found")
    created = _get(row, "created_at")
    updated = _get(row, "updated_at")
    if created is None:
        created = updated
    if updated is None:
        updated = created
    return {
        "id": int(_get(row, "id")) if _get(row, "id") is not None else 0,
        "email": str(_get(row, "email")) if _get(row, "email") is not None else "",
        "password_hash": str(_get(row, "password_hash")) if _get(row, "password_hash") is not None else "",
        "first_name": str(_get(row, "first_name")) if _get(row, "first_name") is not None else None,
        "last_name": str(_get(row, "last_name")) if _get(row, "last_name") is not None else None,
        "age": int(_get(row, "age")) if _get(row, "age") is not None else None,
        "nickname": str(_get(row, "nickname")) if _get(row, "nickname") is not None else None,
        "profile_completed": _bool(_get(row, "profile_completed")),
        "created_at": _ts(created),
        "updated_at": _ts(updated),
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
    return "unique" in s or "duplicate" in s or "uniqueviolation" in s


def handle(inputs, transport=None):
    inputs = inputs or {}
    action = _action(inputs, transport)
    if not action:
        raise ValueError("missing_action")
    conn = _connect()
    try:
        cur = _cursor(conn)
        cur.execute(SCHEMA)
        try:
            cur.execute("UPDATE users SET created_at=COALESCE(created_at, updated_at, NOW()) WHERE created_at IS NULL")
            cur.execute("UPDATE users SET updated_at=COALESCE(updated_at, created_at, NOW()) WHERE updated_at IS NULL")
        except Exception:
            conn.rollback()
            cur = _cursor(conn)
            cur.execute(SCHEMA)
        conn.commit()
        if action == "create_user":
            try:
                cur.execute(f"INSERT INTO users(email,password_hash,first_name,last_name,nickname,age,profile_completed,created_at,updated_at) VALUES(%s,%s,%s,%s,%s,%s,false,NOW(),NOW()) RETURNING {RETURNING}", (inputs.get("email"), inputs.get("password_hash"), inputs.get("first_name"), inputs.get("last_name"), inputs.get("nickname"), inputs.get("age")))
            except Exception as e:
                conn.rollback()
                if _is_unique(e):
                    raise ValueError("duplicate_email")
                raise
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row)
        if action == "get_user_by_email":
            cur.execute(f"SELECT {RETURNING} FROM users WHERE email=%s", (inputs.get("email"),))
            row = cur.fetchone()
            conn.commit()
            if not row:
                raise LookupError("user_not_found")
            return _row_to_user(row)
        if action == "get_user_by_id":
            cur.execute(f"SELECT {RETURNING} FROM users WHERE id=%s", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            if not row:
                raise LookupError("user_not_found")
            return _row_to_user(row)
        if action == "update_profile":
            pc_in = inputs.get("profile_completed")
            pc = True if pc_in is None else _bool(pc_in)
            cur.execute(f"UPDATE users SET first_name=COALESCE(%s,first_name), last_name=COALESCE(%s,last_name), age=COALESCE(%s,age), nickname=COALESCE(%s,nickname), profile_completed=%s, created_at=COALESCE(created_at, updated_at, NOW()), updated_at=NOW() WHERE id=%s RETURNING {RETURNING}", (inputs.get("first_name"), inputs.get("last_name"), inputs.get("age"), inputs.get("nickname"), pc, inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            if not row:
                raise LookupError("user_not_found")
            return _row_to_user(row)
        if action == "update_password_hash":
            cur.execute("UPDATE users SET password_hash=%s, updated_at=NOW() WHERE id=%s RETURNING email, id, password_hash, profile_completed, COALESCE(updated_at, created_at, NOW()) AS updated_at", (inputs.get("password_hash"), inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            if not row:
                raise LookupError("user_not_found")
            if isinstance(row, dict):
                g = row.get
                return {"email": str(g("email")) if g("email") is not None else "", "id": int(g("id")) if g("id") is not None else 0, "password_hash": str(g("password_hash")) if g("password_hash") is not None else "", "profile_completed": _bool(g("profile_completed")), "updated_at": _ts(g("updated_at"))}
            return {"email": str(row[0]) if row[0] is not None else "", "id": int(row[1]) if row[1] is not None else 0, "password_hash": str(row[2]) if row[2] is not None else "", "profile_completed": _bool(row[3]), "updated_at": _ts(row[4])}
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
