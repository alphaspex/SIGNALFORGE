import os
import psycopg2
import psycopg2.extras

_initialized = False


def _init(conn):
    global _initialized
    if _initialized:
        return
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                display_name TEXT DEFAULT '',
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email)")
    conn.commit()
    _initialized = True


def _ser(row):
    if row is None:
        return None
    out = dict(row)
    ts = out.get("created_at")
    if ts is not None and hasattr(ts, "isoformat"):
        out["created_at"] = ts.isoformat()
    return out


def _none(with_hash=False):
    row = {"id": None, "email": None, "display_name": None, "created_at": None}
    if with_hash:
        row["password_hash"] = None
    return row


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    try:
        conn = psycopg2.connect(os.environ["DATABASE_URL"])
    except Exception as e:
        return {"error": str(e)}
    try:
        _init(conn)
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if action == "create_user":
                email = inputs.get("email")
                password_hash = inputs.get("password_hash")
                display_name = inputs.get("display_name") or ""
                if not email or not password_hash:
                    return {"error": "email and password_hash required"}
                try:
                    cur.execute(
                        "INSERT INTO users (email, password_hash, display_name) VALUES (%s, %s, %s) RETURNING id, email, display_name, created_at",
                        (email, password_hash, display_name),
                    )
                    row = cur.fetchone()
                    conn.commit()
                    return _ser(row) if row else {"error": "create failed"}
                except Exception as e:
                    conn.rollback()
                    if "unique" in str(e).lower() or "duplicate" in str(e).lower():
                        return {"error": "duplicate email", "id": None, "email": None, "display_name": None, "created_at": None}
                    return {"error": str(e)}

            if action == "get_user_by_email":
                cur.execute(
                    "SELECT id, email, display_name, password_hash, created_at FROM users WHERE email = %s",
                    (inputs.get("email"),),
                )
                row = cur.fetchone()
                return _ser(row) if row else _none(with_hash=True)

            if action == "get_user_by_id":
                cur.execute(
                    "SELECT id, email, display_name, password_hash, created_at FROM users WHERE id = %s",
                    (inputs.get("id"),),
                )
                row = cur.fetchone()
                return _ser(row) if row else _none(with_hash=True)

            if action == "list_users":
                limit = inputs.get("limit")
                offset = inputs.get("offset")
                limit = 100 if limit is None else max(0, int(limit))
                offset = 0 if offset is None else max(0, int(offset))
                cur.execute(
                    "SELECT id, email, display_name, created_at FROM users ORDER BY id LIMIT %s OFFSET %s",
                    (limit, offset),
                )
                return {"users": [_ser(r) for r in cur.fetchall()]}

            if action == "update_user":
                uid = inputs.get("id")
                if uid is None:
                    return {"error": "id required"}
                fields, params = [], []
                if inputs.get("display_name") is not None:
                    fields.append("display_name = %s")
                    params.append(inputs["display_name"])
                if inputs.get("password_hash") is not None:
                    fields.append("password_hash = %s")
                    params.append(inputs["password_hash"])
                if not fields:
                    cur.execute("SELECT id, email, display_name, created_at FROM users WHERE id = %s", (uid,))
                    row = cur.fetchone()
                    return _ser(row) if row else _none()
                params.append(uid)
                cur.execute(
                    f"UPDATE users SET {', '.join(fields)} WHERE id = %s RETURNING id, email, display_name, created_at",
                    tuple(params),
                )
                row = cur.fetchone()
                conn.commit()
                return _ser(row) if row else _none()

            if action == "delete_user":
                cur.execute("DELETE FROM users WHERE id = %s", (inputs.get("id"),))
                deleted = cur.rowcount > 0
                conn.commit()
                return {"deleted": deleted}

            return {"error": f"unknown action: {action}"}
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        return {"error": str(e)}
    finally:
        conn.close()
