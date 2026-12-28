import os

try:
    import psycopg2
except ImportError:  # fallback to psycopg v3
    import psycopg as psycopg2


def _connect():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not set")
    return psycopg2.connect(database_url)


def _ensure_schema(conn):
    cur = conn.cursor()
    try:
        cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
        cur.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            "id UUID PRIMARY KEY DEFAULT gen_random_uuid(), "
            "email TEXT NOT NULL UNIQUE, "
            "password_hash TEXT NOT NULL, "
            "created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), "
            "CHECK (length(email) > 3)"
            ");"
        )
        cur.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email ON users(email);"
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


def _normalize_email(value):
    if not isinstance(value, str):
        return ""
    return value.strip().lower()


def _row_to_user(row):
    if row is None:
        return None
    return {
        "id": row[0],
        "email": row[1],
        "password_hash": row[2],
        "created_at": row[3],
    }


def _is_unique_violation(exc):
    pgcode = getattr(exc, "pgcode", None)
    if pgcode == "23505":
        return True
    name = exc.__class__.__name__
    if name in ("UniqueViolation", "unique_violation"):
        return True
    diag = getattr(exc, "diag", None)
    if diag is not None and getattr(diag, "sqlstate", None) == "23505":
        return True
    return "23505" in str(exc) or "unique" in str(exc).lower()


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return {"error": "invalid_input"}
    action = inputs.get("action")
    if action not in ("create_user", "get_user_by_email", "get_user_by_id"):
        return {"error": "invalid_input"}
    # Validate before connecting where possible
    email_norm = ""
    password_hash = inputs.get("password_hash")
    user_id = inputs.get("id")
    if action == "create_user":
        email_norm = _normalize_email(inputs.get("email"))
        if len(email_norm) <= 3 or not isinstance(password_hash, str) or not password_hash:
            return {"error": "invalid_input"}
    elif action == "get_user_by_email":
        email_norm = _normalize_email(inputs.get("email"))
        if not email_norm:
            return {"error": "invalid_input"}
    elif action == "get_user_by_id":
        if not isinstance(user_id, str) or not user_id.strip():
            return {"error": "invalid_input"}
    conn = None
    cur = None
    try:
        conn = _connect()
        _ensure_schema(conn)
        cur = conn.cursor()
        if action == "create_user":
            try:
                cur.execute(
                    "INSERT INTO users(email, password_hash) "
                    "VALUES (lower(trim(%s)), %s) "
                    "RETURNING id::text, email, created_at::text;",
                    (email_norm, password_hash),
                )
                row = cur.fetchone()
                conn.commit()
            except Exception as exc:
                conn.rollback()
                if _is_unique_violation(exc):
                    return {"error": "duplicate_email"}
                raise
            if row is None:
                return {"error": "invalid_input"}
            return {"id": row[0], "email": row[1], "created_at": row[2]}
        elif action == "get_user_by_email":
            cur.execute(
                "SELECT id::text, email, password_hash, created_at::text "
                "FROM users WHERE email = lower(trim(%s)) LIMIT 1;",
                (email_norm,),
            )
            row = cur.fetchone()
            conn.rollback()
            return {"user": _row_to_user(row)}
        else:  # get_user_by_id
            try:
                cur.execute(
                    "SELECT id::text,email,password_hash,created_at::text FROM users WHERE id=%s::uuid;",
                    (user_id.strip(),),
                )
                row = cur.fetchone()
            except Exception:
                conn.rollback()
                return {"user": None}
            conn.rollback()
            return {"user": _row_to_user(row)}
    except Exception:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        return {"error": "invalid_input"}
    finally:
        if cur is not None:
            try:
                cur.close()
            except Exception:
                pass
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
