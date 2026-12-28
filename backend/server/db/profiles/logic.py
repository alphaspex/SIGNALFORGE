import os
import psycopg
from psycopg.rows import dict_row

ALLOWED_CALLERS = ['operations/auth', 'operations/profile']
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = {
    'allowed_callers': ALLOWED_CALLERS,
    'actions': ['profiles.get_by_user_id', 'profiles.upsert_by_user_id'],
}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _normalize_str(value):
    if value is None:
        return None
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return None


def _normalize_age(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return None
        digits = stripped[1:] if stripped[0] in ('-', '+') else stripped
        if not digits or not digits.isdigit():
            return None
        try:
            return int(stripped)
        except Exception:
            return None
    return None


def _convert_row(row):
    if row is None:
        return None
    result = {}
    for key in ('id', 'user_id', 'first_name', 'last_name', 'age', 'created_at', 'updated_at', 'nickname'):
        value = row.get(key) if isinstance(row, dict) else getattr(row, key, None)
        if key in ('created_at', 'updated_at') and value is not None:
            if hasattr(value, 'isoformat'):
                value = value.isoformat()
            else:
                value = str(value)
        result[key] = value
    return result


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = transport.get('action') or inputs.get('action')
    conn = None
    cur = None
    try:
        database_url = os.environ["DATABASE_URL"]
        conn = psycopg.connect(database_url, row_factory=dict_row)
        cur = conn.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS profiles (id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE, first_name TEXT NULL DEFAULT NULL, last_name TEXT NULL DEFAULT NULL, age INTEGER NULL DEFAULT NULL, nickname TEXT NULL DEFAULT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())")
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_profiles_user_id_unique ON profiles(user_id)")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_profiles_user_id ON profiles(user_id)")
        conn.commit()

        if action == 'profiles.get_by_user_id':
            user_id = inputs.get('user_id')
            if not _is_int(user_id):
                conn.rollback()
                return {"error": "user_id is required and must be int"}
            cur.execute("SELECT id,user_id,first_name,last_name,age,created_at,updated_at,nickname FROM profiles WHERE user_id=%s", (user_id,))
            row = cur.fetchone()
            conn.commit()
            return _convert_row(row)

        elif action == 'profiles.upsert_by_user_id':
            user_id = inputs.get('user_id')
            if not _is_int(user_id):
                conn.rollback()
                return {"error": "user_id is required and must be int"}
            first_name = _normalize_str(inputs.get('first_name'))
            last_name = _normalize_str(inputs.get('last_name'))
            age = _normalize_age(inputs.get('age'))
            nickname = _normalize_str(inputs.get('nickname'))
            cur.execute("INSERT INTO profiles(user_id,first_name,last_name,age,nickname,updated_at) VALUES (%s,%s,%s,%s,%s,NOW()) ON CONFLICT(user_id) DO UPDATE SET first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name, age=EXCLUDED.age, nickname=EXCLUDED.nickname, updated_at=NOW() RETURNING id,user_id,first_name,last_name,age,nickname,created_at,updated_at", (user_id, first_name, last_name, age, nickname))
            row = cur.fetchone()
            conn.commit()
            return _convert_row(row)

        else:
            conn.rollback()
            return {"error": "unknown action: " + str(action)}
    except Exception as e:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        return {"error": str(e)}
    finally:
        try:
            if cur is not None:
                cur.close()
        except Exception:
            pass
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass
