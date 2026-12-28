import os
import psycopg2
from psycopg2.extras import RealDictCursor

ALLOWED_CALLERS = ['operations/auth', 'operations/profile']
OUTBOUND_BRIDGES = []
ROUTES = []
RULES = {
    'allowed_callers': ALLOWED_CALLERS,
    'actions': ['profiles.get_by_user_id', 'profiles.upsert_by_user_id'],
}


def _convert_row(row):
    if row is None:
        return None
    result = {}
    for key in ('id', 'user_id', 'first_name', 'last_name', 'age', 'nickname', 'created_at', 'updated_at'):
        value = row.get(key) if isinstance(row, dict) else getattr(row, key, None)
        if key in ('created_at', 'updated_at') and value is not None:
            if hasattr(value, 'isoformat'):
                value = value.isoformat()
            else:
                value = str(value)
        result[key] = value
    return result


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = transport.get('action') or inputs.get('action')
    database_url = os.environ["DATABASE_URL"]
    conn = psycopg2.connect(database_url)
    cur = None
    try:
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute("CREATE TABLE IF NOT EXISTS profiles (id SERIAL PRIMARY KEY, user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE, first_name TEXT NOT NULL, last_name TEXT NOT NULL, age INTEGER NOT NULL CHECK (age > 0), nickname TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW())")
        cur.execute("CREATE INDEX IF NOT EXISTS idx_profiles_user_id ON profiles(user_id)")
        conn.commit()

        if action == 'profiles.get_by_user_id':
            user_id = inputs.get('user_id')
            if not _is_int(user_id):
                conn.rollback()
                return {"error": "user_id is required and must be int"}
            cur.execute("SELECT id,user_id,first_name,last_name,age,nickname,created_at,updated_at FROM profiles WHERE user_id=$1", (user_id,))
            row = cur.fetchone()
            conn.commit()
            return _convert_row(row)

        elif action == 'profiles.upsert_by_user_id':
            user_id = inputs.get('user_id')
            first_name = inputs.get('first_name')
            last_name = inputs.get('last_name')
            age = inputs.get('age')
            nickname = inputs.get('nickname')
            if not _is_int(user_id):
                conn.rollback()
                return {"error": "user_id is required and must be int"}
            if not isinstance(first_name, str) or not first_name.strip():
                conn.rollback()
                return {"error": "first_name is required and must be non-empty"}
            if not isinstance(last_name, str) or not last_name.strip():
                conn.rollback()
                return {"error": "last_name is required and must be non-empty"}
            if not _is_int(age) or age <= 0:
                conn.rollback()
                return {"error": "age is required and must be int > 0"}
            if not isinstance(nickname, str) or not nickname.strip():
                conn.rollback()
                return {"error": "nickname is required and must be non-empty"}
            cur.execute("INSERT INTO profiles(user_id,first_name,last_name,age,nickname,updated_at) VALUES ($1,$2,$3,$4,$5,NOW()) ON CONFLICT(user_id) DO UPDATE SET first_name=EXCLUDED.first_name, last_name=EXCLUDED.last_name, age=EXCLUDED.age, nickname=EXCLUDED.nickname, updated_at=NOW() RETURNING id,user_id,first_name,last_name,age,nickname,created_at,updated_at", (user_id, first_name, last_name, age, nickname))
            row = cur.fetchone()
            conn.commit()
            return _convert_row(row)

        else:
            conn.rollback()
            return {"error": "unknown action: " + str(action)}
    except Exception as e:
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
            conn.close()
        except Exception:
            pass
