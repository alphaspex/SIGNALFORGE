import os
from datetime import datetime, timezone

COLS = "id,email,password_hash,first_name,last_name,age,nickname,profile_completed,created_at,updated_at"


def _now():
    return datetime.now(timezone.utc).isoformat()


def _connect():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL not set")
    try:
        import psycopg2
    except ImportError:
        import psycopg as psycopg2
    return psycopg2.connect(url)


def _init(cur):
    cur.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, first_name TEXT, last_name TEXT, age INTEGER, nickname TEXT, profile_completed BOOLEAN NOT NULL DEFAULT FALSE, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)")


def _user(row):
    if not row:
        return None
    if isinstance(row, dict):
        return {"id": int(row["id"]), "email": row["email"], "password_hash": row["password_hash"], "first_name": row.get("first_name"), "last_name": row.get("last_name"), "age": row.get("age"), "nickname": row.get("nickname"), "profile_completed": bool(row["profile_completed"]), "created_at": row["created_at"], "updated_at": row["updated_at"]}
    return {"id": int(row[0]), "email": row[1], "password_hash": row[2], "first_name": row[3], "last_name": row[4], "age": row[5], "nickname": row[6], "profile_completed": bool(row[7]), "created_at": row[8], "updated_at": row[9]}


def _action(inputs, transport):
    if isinstance(inputs, dict) and inputs.get("action"):
        return inputs["action"]
    if isinstance(transport, dict):
        return transport.get("action") or transport.get("route") or transport.get("operation")
    if isinstance(transport, str):
        return transport
    return None


def handle(inputs, transport=None):
    inputs = inputs or {}
    action = _action(inputs, transport)
    if not action:
        return {"error": "missing_action"}
    try:
        conn = _connect()
    except Exception as e:
        return {"error": str(e)}
    try:
        cur = conn.cursor()
        _init(cur)
        if action == "create_user":
            if not inputs.get("email") or not inputs.get("password_hash"):
                return {"error": "missing_required_field"}
            now = _now()
            try:
                cur.execute(f"INSERT INTO users (email,password_hash,first_name,last_name,age,nickname,profile_completed,created_at,updated_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING {COLS}", (inputs["email"], inputs["password_hash"], inputs.get("first_name"), inputs.get("last_name"), inputs.get("age"), inputs.get("nickname"), bool(inputs.get("profile_completed", False)), now, now))
            except Exception as e:
                conn.rollback()
                if "unique" in str(e).lower() or "duplicate" in str(e).lower():
                    return {"error": "duplicate_email"}
                raise
            row = cur.fetchone()
            conn.commit()
            return _user(row)
        if action == "get_user_by_email":
            cur.execute(f"SELECT {COLS} FROM users WHERE email=%s", (inputs.get("email"),))
            row = cur.fetchone()
            conn.commit()
            return _user(row) or {"error": "not_found"}
        if action == "get_user_by_id":
            cur.execute(f"SELECT {COLS} FROM users WHERE id=%s", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            return _user(row) or {"error": "not_found"}
        if action == "update_profile":
            if inputs.get("id") is None:
                return {"error": "missing_required_field"}
            fields, vals = [], []
            for k in ("first_name", "last_name", "age", "nickname", "profile_completed"):
                if k in inputs and inputs[k] is not None:
                    fields.append(f"{k}=%s")
                    vals.append(bool(inputs[k]) if k == "profile_completed" else inputs[k])
            fields.append("updated_at=%s")
            vals.append(_now())
            vals.append(inputs["id"])
            cur.execute(f"UPDATE users SET {','.join(fields)} WHERE id=%s RETURNING {COLS}", tuple(vals))
            row = cur.fetchone()
            conn.commit()
            return _user(row) or {"error": "not_found"}
        if action == "update_password_hash":
            cur.execute("UPDATE users SET password_hash=%s,updated_at=%s WHERE id=%s RETURNING email,id,password_hash,profile_completed,updated_at", (inputs.get("password_hash"), _now(), inputs.get("id")))
            row = cur.fetchone()
            conn.commit()
            if not row:
                return {"error": "not_found"}
            if isinstance(row, dict):
                return {"email": row["email"], "id": int(row["id"]), "password_hash": row["password_hash"], "profile_completed": bool(row["profile_completed"]), "updated_at": row["updated_at"]}
            return {"email": row[0], "id": int(row[1]), "password_hash": row[2], "profile_completed": bool(row[3]), "updated_at": row[4]}
        if action == "delete_user":
            cur.execute("DELETE FROM users WHERE id=%s RETURNING id", (inputs.get("id"),))
            row = cur.fetchone()
            conn.commit()
            return {"deleted": bool(row), "id": int(inputs.get("id") or 0)}
        return {"error": "unknown_action"}
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        return {"error": str(e)}
    finally:
        try:
            conn.close()
        except Exception:
            pass
