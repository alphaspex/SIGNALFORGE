import os


def _connect():
    database_url = os.environ.get('DATABASE_URL')
    if database_url is None or str(database_url).strip() == '':
        raise RuntimeError('DATABASE_URL environment variable is not set: configure a single DATABASE_URL Postgres connection string')
    database_url = str(database_url).strip()
    try:
        import psycopg
    except ImportError:
        import psycopg2
        return psycopg2.connect(database_url)
    return psycopg.connect(database_url)


def _init(conn):
    cur = conn.cursor()
    try:
        cur.execute("""CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            first_name TEXT,
            last_name TEXT,
            age INTEGER,
            nickname TEXT,
            profile_filled BOOLEAN NOT NULL DEFAULT false,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )""")
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique_idx ON users(email)")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS email TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS first_name TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_name TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS age INTEGER")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS nickname TEXT")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS profile_filled BOOLEAN NOT NULL DEFAULT false")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT now()")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT now()")
        conn.commit()
    finally:
        try:
            cur.close()
        except Exception:
            pass


def _convert(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if hasattr(v, 'isoformat'):
        try:
            return v.isoformat()
        except Exception:
            return str(v)
    return v


def _fetchone_dict(cur):
    desc = cur.description
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return {k: _convert(v) for k, v in row.items()}
    cols = [d[0] for d in desc] if desc else []
    return {cols[i]: _convert(row[i]) for i in range(len(cols))}


def _is_filled(v):
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip() != ''
    return True


def _full_user(row):
    return {
        'id': int(row['id']),
        'email': str(row['email']),
        'password_hash': str(row['password_hash']) if row.get('password_hash') is not None else None,
        'first_name': row.get('first_name'),
        'last_name': row.get('last_name'),
        'age': int(row['age']) if row.get('age') is not None else None,
        'nickname': row.get('nickname'),
        'profile_filled': bool(row['profile_filled']),
        'created_at': str(row['created_at']) if row.get('created_at') is not None else None,
    }


def _profile_user(row):
    return {
        'id': int(row['id']),
        'email': str(row['email']),
        'first_name': row.get('first_name'),
        'last_name': row.get('last_name'),
        'age': int(row['age']) if row.get('age') is not None else None,
        'nickname': row.get('nickname'),
        'profile_filled': bool(row['profile_filled']),
        'created_at': str(row['created_at']) if row.get('created_at') is not None else None,
    }


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action')
    conn = None
    cur = None
    try:
        conn = _connect()
        _init(conn)
        cur = conn.cursor()
        if action == 'create_user':
            email = inputs.get('email')
            password_hash = inputs.get('password_hash')
            if email is None or password_hash is None:
                raise ValueError('missing_fields')
            try:
                cur.execute("INSERT INTO users (email, password_hash, profile_filled) VALUES (%s, %s, false) RETURNING id, email, profile_filled, created_at", (email, password_hash))
            except Exception as e:
                conn.rollback()
                msg = str(e).lower()
                if 'unique' in msg or 'duplicate' in msg:
                    raise ValueError('duplicate_email') from e
                raise
            row = _fetchone_dict(cur)
            conn.commit()
            return {'id': int(row['id']), 'email': str(row['email']), 'profile_filled': bool(row['profile_filled']), 'created_at': str(row['created_at'])}
        elif action == 'get_user_by_email':
            email = inputs.get('email')
            cur.execute("SELECT id, email, password_hash, first_name, last_name, age, nickname, profile_filled, created_at FROM users WHERE email = %s", (email,))
            row = _fetchone_dict(cur)
            if row is None:
                raise LookupError('user not found')
            return _full_user(row)
            cur.execute("INSERT INTO users (email, password_hash, profile_filled) VALUES (%s, %s, false) RETURNING id, email, profile_filled, created_at", (email, password_hash))
            uid = inputs.get('id')
            cur.execute("SELECT id, email, first_name, last_name, age, nickname, profile_filled, created_at FROM users WHERE id = %s", (uid,))
            existing = _fetchone_dict(cur)
            if existing is None:
                raise LookupError('user not found')
            allowed = ['first_name', 'last_name', 'nickname', 'age']
            merged = {k: existing.get(k) for k in allowed}
            updates = {}
            for k in allowed:
                if k in inputs:
                    updates[k] = inputs[k]
                    merged[k] = inputs[k]
            profile_filled = all(_is_filled(merged.get(k)) for k in allowed)
            set_parts = []
            params = []
            for k in allowed:
                if k in updates:
                    set_parts.append(k + ' = %s')
                    params.append(updates[k])
            set_parts.append('profile_filled = %s')
            params.append(profile_filled)
            set_parts.append('updated_at = now()')
            params.append(uid)
            sql = "UPDATE users SET " + ', '.join(set_parts) + " WHERE id = %s RETURNING id, email, first_name, last_name, age, nickname, profile_filled, created_at"
            cur.execute(sql, tuple(params))
            row = _fetchone_dict(cur)
            if row is None:
                conn.rollback()
                raise LookupError('user not found')
            conn.commit()
            return _profile_user(row)
        elif action == 'update_password_hash':
            uid = inputs.get('id')
            password_hash = inputs.get('password_hash')
            cur.execute("UPDATE users SET password_hash = %s, updated_at = now() WHERE id = %s RETURNING id", (password_hash, uid))
            row = _fetchone_dict(cur)
            if row is None:
                conn.rollback()
                raise LookupError('user not found')
            conn.commit()
            return {'id': int(row['id'])}
        elif action == 'delete_user':
            uid = inputs.get('id')
            cur.execute("DELETE FROM users WHERE id = %s", (uid,))
            deleted = cur.rowcount > 0 if cur.rowcount is not None else False
            conn.commit()
            return {'deleted': bool(deleted)}
        else:
            raise ValueError('unknown_action')
    except Exception:
        try:
            if conn is not None:
                conn.rollback()
        except Exception:
            pass
        raise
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
