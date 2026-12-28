import os
import uuid

try:
    import psycopg2
except ImportError:  # pragma: no cover
    import psycopg as psycopg2


def _get_conn(database_url=None):
    url = database_url or os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL not configured")
    return psycopg2.connect(url)


def _ensure_schema(conn):
    cur = conn.cursor()
    try:
        cur.execute("CREATE TABLE IF NOT EXISTS user_profiles (user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE, first_name TEXT NULL, last_name TEXT NULL, age INTEGER NULL CHECK (age IS NULL OR (age >= 0 AND age <= 150)), nickname TEXT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())")
    finally:
        cur.close()


def _row_to_profile(row):
    if row is None:
        return None
    user_id, first_name, last_name, age, nickname, created_at, updated_at = row
    return {
        "user_id": str(user_id) if user_id is not None else None,
        "first_name": first_name,
        "last_name": last_name,
        "age": age,
        "nickname": nickname,
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else (str(created_at) if created_at is not None else None),
        "updated_at": updated_at.isoformat() if hasattr(updated_at, "isoformat") else (str(updated_at) if updated_at is not None else None),
    }


def _clean_string(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("invalid_string")
    trimmed = value.strip()
    return trimmed if trimmed != "" else None


def _is_fk_violation(exc):
    if getattr(exc, "pgcode", None) == "23503":
        return True
    return exc.__class__.__name__ == "ForeignKeyViolation"


def handle(inputs: dict, transport: dict) -> dict:
    inputs = inputs or {}
    transport = transport or {}
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        return {"error": "database_url_not_configured"}
    action = inputs.get("action") or transport.get("action")
    if action not in ("get_profile_by_user_id", "upsert_profile"):
        return {"error": "unknown_action"}
    user_id = inputs.get("user_id")
    if not isinstance(user_id, str) or not user_id.strip():
        return {"error": "invalid_user_id"}
    try:
        uuid.UUID(user_id.strip())
    except Exception:
        return {"error": "invalid_user_id"}
    user_id = user_id.strip()
    first_name = last_name = nickname = None
    age = None
    if action == "upsert_profile":
        try:
            first_name = _clean_string(inputs.get("first_name"))
            last_name = _clean_string(inputs.get("last_name"))
            nickname = _clean_string(inputs.get("nickname"))
        except ValueError:
            return {"error": "invalid_string"}
        age = inputs.get("age")
        if age is not None:
            if isinstance(age, bool) or not isinstance(age, int):
                return {"error": "invalid_age"}
            if age < 0 or age > 150:
                return {"error": "invalid_age"}
    conn = None
    try:
        conn = _get_conn(database_url)
        _ensure_schema(conn)
        conn.commit()
        cur = conn.cursor()
        try:
            if action == "get_profile_by_user_id":
                cur.execute(
                    "SELECT user_id::text, first_name, last_name, age, nickname, created_at, updated_at FROM user_profiles WHERE user_id=%s::uuid",
                    [user_id],
                )
                row = cur.fetchone()
                conn.commit()
                return {"profile": _row_to_profile(row)}
            cur.execute(
                """
                INSERT INTO user_profiles(user_id, first_name, last_name, age, nickname)
                VALUES(%s::uuid,%s,%s,%s,%s)
                ON CONFLICT(user_id) DO UPDATE SET
                  first_name=COALESCE(EXCLUDED.first_name, user_profiles.first_name),
                  last_name=COALESCE(EXCLUDED.last_name, user_profiles.last_name),
                  age=COALESCE(EXCLUDED.age, user_profiles.age),
                  nickname=COALESCE(EXCLUDED.nickname, user_profiles.nickname),
                  updated_at=NOW()
                RETURNING user_id::text AS user_id, first_name, last_name, age, nickname, created_at, updated_at
                """,
                [user_id, first_name, last_name, age, nickname],
            )
            row = cur.fetchone()
            conn.commit()
            return {"profile": _row_to_profile(row)}
        finally:
            cur.close()
    except Exception as e:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        if _is_fk_violation(e):
            return {"error": "foreign_key_violation"}
        return {"error": str(e)[:500]}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
