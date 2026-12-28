import os

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/auth', 'operations/profile']
RULES = [
    'Read Postgres connection only via DATABASE_URL lazily inside handle.',
    'Parameterized queries only with $1, $2 placeholders, never string-format SQL.',
    'Never store plaintext password, only store provided password_hash.',
    'Never return password_hash except in users.get_by_email.',
    'users.get_by_email is only callable by operations/auth when caller is provided in transport.',
    'Single-statement transaction per action with commit, rollback on error, and close in finally.',
]


def _iso(value):
    if value is None:
        return None
    if hasattr(value, 'isoformat'):
        return value.isoformat()
    return str(value)


def _init_schema(cur, conn):
    cur.execute("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())")
    cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique_idx ON users(email)")
    conn.commit()


def _is_unique_violation(exc):
    if getattr(exc, 'pgcode', None) == '23505':
        return True
    if exc.__class__.__name__ == 'UniqueViolation':
        return True
    diag = getattr(exc, 'diag', None)
    if diag is not None and getattr(diag, 'sqlstate', None) == '23505':
        return True
    return '23505' in str(exc)


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = inputs.get('action') or transport.get('action')
    if action not in ('users.create', 'users.get_by_email', 'users.get_by_id'):
        return {"ok": False, "error": "unknown_action"}
    if action == 'users.get_by_email':
        caller = transport.get('caller') or transport.get('caller_id') or transport.get('source') or transport.get('service')
        if caller is not None and caller != 'operations/auth':
            return {"ok": False, "error": "forbidden"}
    if action == 'users.create':
        email = inputs.get('email')
        password_hash = inputs.get('password_hash')
        if not isinstance(email, str) or not email or not isinstance(password_hash, str) or not password_hash:
            return {"ok": False, "error": "invalid_input"}
    elif action == 'users.get_by_email':
        email = inputs.get('email')
        if not isinstance(email, str) or not email:
            return {"ok": False, "error": "invalid_input"}
    elif action == 'users.get_by_id':
        user_id = inputs.get('id')
        if not isinstance(user_id, int) or isinstance(user_id, bool):
            return {"ok": False, "error": "invalid_input"}
    try:
        database_url = os.environ['DATABASE_URL']
    except KeyError:
        return {"ok": False, "error": "db_error"}
    try:
        import psycopg2
    except ImportError:
        try:
            import psycopg as psycopg2
        except ImportError:
            return {"ok": False, "error": "db_error"}
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        _init_schema(cur, conn)
        if action == 'users.create':
            cur.execute("INSERT INTO users(email,password_hash) VALUES ($1,$2) RETURNING id,email,created_at", (inputs.get('email'), inputs.get('password_hash')))
            row = cur.fetchone()
            conn.commit()
            if row is None:
                return {"ok": False, "error": "db_error"}
            return {"ok": True, "data": {"id": row[0], "email": row[1], "created_at": _iso(row[2])}}
        elif action == 'users.get_by_email':
            cur.execute("SELECT id,email,password_hash,created_at FROM users WHERE email=$1 LIMIT 1", (inputs.get('email'),))
            row = cur.fetchone()
            conn.commit()
            if row is None:
                return {"ok": True, "data": None}
            return {"ok": True, "data": {"id": row[0], "email": row[1], "password_hash": row[2], "created_at": _iso(row[3])}}
        else:
            cur.execute("SELECT id,email,created_at FROM users WHERE id=$1 LIMIT 1", (inputs.get('id'),))
            row = cur.fetchone()
            conn.commit()
            if row is None:
                return {"ok": True, "data": None}
            return {"ok": True, "data": {"id": row[0], "email": row[1], "created_at": _iso(row[2])}}
    except Exception as exc:
        if conn is not None:
            try:
                conn.rollback()
            except Exception:
                pass
        if action == 'users.create' and _is_unique_violation(exc):
            return {"ok": False, "error": "duplicate", "message": "email already exists"}
        return {"ok": False, "error": "db_error"}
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
