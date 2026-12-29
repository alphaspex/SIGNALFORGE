import os
from datetime import datetime, timezone

COLS = ["id", "email", "password_hash", "first_name", "last_name", "age", "nickname", "profile_completed", "created_at", "updated_at"]
PW_COLS = ["email", "id", "password_hash", "profile_completed", "updated_at"]
SCHEMA = "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, first_name TEXT, last_name TEXT, age INTEGER, nickname TEXT, profile_completed BOOLEAN NOT NULL DEFAULT FALSE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())"
RETURNING = "id, email, password_hash, first_name, last_name, age, nickname, profile_completed, COALESCE(created_at::text, updated_at::text, NOW()::text) AS created_at, COALESCE(updated_at::text, created_at::text, NOW()::text) AS updated_at"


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


def _get(row, key, cols=COLS):
    if isinstance(row, dict):
        return row.get(key)
    i = cols.index(key)
    return row[i] if i < len(row) else None


def _s(v):
    return str(v) if v is not None else ""


def _sn(v):
    return str(v) if v is not None else None


def _row_to_user(row):
    if not row:
        raise LookupError("user_not_found")
    created = _get(row, "created_at")
    updated = _get(row, "updated_at")
    if created is None or (isinstance(created, str) and not created.strip()):
        created = updated
    if updated is None or (isinstance(updated, str) and not updated.strip()):
        updated = created
    uid = _get(row, "id")
    age = _get(row, "age")
    return {
        "id": int(uid) if uid is not None else 0,
        "email": _s(_get(row, "email")),
        "password_hash": _s(_get(row, "password_hash")),
        "first_name": _sn(_get(row, "first_name")),
        "last_name": _sn(_get(row, "last_name")),
        "age": int(age) if age is not None else None,
        "nickname": _sn(_get(row, "nickname")),
        "profile_completed": _bool(_get(row, "profile_completed")),
        "created_at": _ts(created),
        "updated_at": _ts(updated),
    }


def _row_to_pw(row):
    if not row:
        raise LookupError("user_not_found")
    uid = _get(row, "id", PW_COLS)
    return {
        "email": _s(_get(row, "email", PW_COLS)),
        "id": int(uid) if uid is not None else 0,
        "password_hash": _s(_get(row, "password_hash", PW_COLS)),
        "profile_completed": _bool(_get(row, "profile_completed", PW_COLS)),
        "updated_at": _ts(_get(row, "updated_at", PW_COLS)),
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
        conn.commit()
        if action == "create_user":
            try:
                cur.execute(f"INSERT INTO users(email,password_hash,first_name,last_name,nickname,age,profile_completed,created_at,updated_at) VALUES(%s,%s,%s,%s,%s,%s,false,NOW()::text,NOW()::text) RETURNING {RETURNING}", (inputs.get("email"), inputs.get("password_hash"), inputs.get("first_name"), inputs.get("last_name"), inputs.get("nickname"), inputs.get("age")))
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
            return _row_to_user(row)
        if action == "get_user_by_id":
            cur.execute(f"SELECT {RETURNING} FROM users WHERE id=%s", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row)
        if action == "update_profile":
            pc_in = inputs.get("profile_completed")
            pc = None if pc_in is None else _bool(pc_in)
            cur.execute(f"UPDATE users SET first_name=COALESCE(%s,first_name), last_name=COALESCE(%s,last_name), age=COALESCE(%s,age), nickname=COALESCE(%s,nickname), profile_completed=COALESCE(%s,profile_completed), created_at=COALESCE(created_at::text,updated_at::text,NOW()::text), updated_at=NOW()::text WHERE id=%s RETURNING {RETURNING}", (inputs.get("first_name"), inputs.get("last_name"), inputs.get("age"), inputs.get("nickname"), pc, inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            return _row_to_user(row)
        if action == "update_password_hash":
            cur.execute("UPDATE users SET password_hash=%s, updated_at=NOW()::text WHERE id=%s RETURNING email, id, password_hash, profile_completed, COALESCE(updated_at::text,created_at::text,NOW()::text) AS updated_at", (inputs.get("password_hash"), inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            return _row_to_pw(row)
        if action == "delete_user":
            cur.execute("DELETE FROM users WHERE id=%s RETURNING id", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            rid = _get(row, "id") if row else None
            uid = rid if rid is not None else inputs.get("id")
            return {"deleted": bool(row), "id": int(uid) if uid is not None else 0}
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
