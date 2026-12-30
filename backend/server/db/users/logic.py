import os
import psycopg2
import psycopg2.extras
import psycopg2.errors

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
                display_name TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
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


def _norm_email(v):
    return str(v).strip().lower() if v is not None else ""


def _is_unique(e):
    if isinstance(e, (psycopg2.errors.UniqueViolation, psycopg2.IntegrityError)):
        return getattr(e, "pgcode", None) in (None, "23505") or getattr(getattr(e, "diag", None), "sqlstate", None) == "23505"
    return getattr(e, "pgcode", None) == "23505" or "23505" in str(e) or "unique" in str(e).lower() or "duplicate" in str(e).lower()


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get("action") or transport.get("action")
    try:
        conn = psycopg2.connect(os.environ["DATABASE_URL"])
    except Exception as e:
        print(f"db/users connect error: {e}")
        return {"error": "database_error", "message": str(e), "status": 500}
    try:
        _init(conn)
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if action == "create_user":
                email = _norm_email(inputs.get("email"))
                password_hash = inputs.get("password_hash")
                if not email or not password_hash or not str(password_hash).strip():
                    return {"error": "validation_error", "message": "email and password_hash are required", "status": 400}
                display_name = str(inputs.get("display_name") or "").strip()
                if not display_name:
                    display_name = email.split("@")[0] or email
                try:
                    cur.execute("SELECT id FROM users WHERE email = %s", (email,))
                    if cur.fetchone():
                        return {"error": "duplicate_email", "message": "An account with this email already exists", "status": 409}
                    cur.execute(
                        "INSERT INTO users(email,password_hash,display_name) VALUES(%s,%s,%s) RETURNING id,email,display_name,created_at",
                        (email, password_hash, display_name),
                    )
                    row = cur.fetchone()
                    conn.commit()
                    return _ser(row)
                except Exception as e:
                    conn.rollback()
                    print(f"db/users create_user error: {e}")
                    if _is_unique(e):
                        return {"error": "duplicate_email", "message": "An account with this email already exists", "status": 409}
                    return {"error": "database_error", "message": str(e), "status": 500}

            if action == "get_user_by_email":
                email = _norm_email(inputs.get("email"))
                if not email:
                    return {"error": "validation_error", "message": "email and password_hash are required", "status": 400}
                cur.execute(
                    "SELECT id,email,display_name,password_hash,created_at FROM users WHERE email = %s",
                    (email,),
                )
                row = cur.fetchone()
                if not row:
                    return {"error": "not_found", "message": "User not found", "status": 404}
                return _ser(row)

            if action == "get_user_by_id":
                cur.execute(
                    "SELECT id,email,display_name,password_hash,created_at FROM users WHERE id = %s",
                    (inputs.get("id"),),
                )
                row = cur.fetchone()
                if not row:
                    return {"error": "not_found", "message": "User not found", "status": 404}
                return _ser(row)

            if action == "list_users":
                try:
                    limit = 100 if inputs.get("limit") is None else max(0, int(inputs["limit"]))
                    offset = 0 if inputs.get("offset") is None else max(0, int(inputs["offset"]))
                except Exception:
                    limit, offset = 100, 0
                cur.execute(
                    "SELECT id,email,display_name,created_at FROM users ORDER BY id LIMIT %s OFFSET %s",
                    (limit, offset),
                )
                return {"users": [_ser(r) for r in cur.fetchall()]}

            if action == "update_user":
                uid = inputs.get("id")
                if uid is None:
                    return {"error": "validation_error", "message": "id is required", "status": 400}
                fields, params = [], []
                if inputs.get("display_name") is not None:
                    fields.append("display_name = %s")
                    params.append(str(inputs["display_name"]).strip())
                if inputs.get("password_hash") is not None:
                    fields.append("password_hash = %s")
                    params.append(inputs["password_hash"])
                if not fields:
                    cur.execute("SELECT id,email,display_name,created_at FROM users WHERE id = %s", (uid,))
                    row = cur.fetchone()
                    return _ser(row) if row else {"error": "not_found", "message": "User not found", "status": 404}
                params.append(uid)
                cur.execute(
                    f"UPDATE users SET {', '.join(fields)} WHERE id = %s RETURNING id,email,display_name,created_at",
                    tuple(params),
                )
                row = cur.fetchone()
                conn.commit()
                return _ser(row) if row else {"error": "not_found", "message": "User not found", "status": 404}

            if action == "delete_user":
                cur.execute("DELETE FROM users WHERE id = %s", (inputs.get("id"),))
                deleted = cur.rowcount > 0
                conn.commit()
                return {"deleted": deleted}

            return {"error": "validation_error", "message": f"unknown action: {action}", "status": 400}
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        print(f"db/users error: {e}")
        if _is_unique(e):
            return {"error": "duplicate_email", "message": "An account with this email already exists", "status": 409}
        return {"error": "database_error", "message": str(e), "status": 500}
    finally:
        conn.close()
