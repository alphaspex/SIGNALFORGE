import os


def _connect():
    database_url = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL') or os.environ.get('PG_URL')
    try:
        import psycopg2
        import psycopg2.extras
        if database_url:
            return psycopg2.connect(database_url)
        return psycopg2.connect(
            host=os.environ.get('PGHOST') or os.environ.get('POSTGRES_HOST') or os.environ.get('DB_HOST') or 'localhost',
            port=int(os.environ.get('PGPORT') or os.environ.get('POSTGRES_PORT') or os.environ.get('DB_PORT') or 5432),
            dbname=os.environ.get('PGDATABASE') or os.environ.get('POSTGRES_DB') or os.environ.get('DB_NAME') or os.environ.get('PGDB') or 'postgres',
            user=os.environ.get('PGUSER') or os.environ.get('POSTGRES_USER') or os.environ.get('DB_USER') or 'postgres',
            password=os.environ.get('PGPASSWORD') or os.environ.get('POSTGRES_PASSWORD') or os.environ.get('DB_PASSWORD') or '',
        )
    except ImportError:
        import psycopg
        if database_url:
            return psycopg.connect(database_url)
        return psycopg.connect(
            host=os.environ.get('PGHOST') or os.environ.get('POSTGRES_HOST') or os.environ.get('DB_HOST') or 'localhost',
            port=int(os.environ.get('PGPORT') or os.environ.get('POSTGRES_PORT') or os.environ.get('DB_PORT') or 5432),
            dbname=os.environ.get('PGDATABASE') or os.environ.get('POSTGRES_DB') or os.environ.get('DB_NAME') or os.environ.get('PGDB') or 'postgres',
            user=os.environ.get('PGUSER') or os.environ.get('POSTGRES_USER') or os.environ.get('DB_USER') or 'postgres',
            password=os.environ.get('PGPASSWORD') or os.environ.get('POSTGRES_PASSWORD') or os.environ.get('DB_PASSWORD') or '',
        )


def _init(conn):
    cur = conn.cursor()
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
    conn.commit()
    cur.close()


def _convert(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    # datetime/date -> isoformat string
    if hasattr(v, 'isoformat'):
        try:
            return v.isoformat()
        except Exception:
            return str(v)
    return v


def _fetchone_dict(cur):
    row = cur.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return {k: _convert(v) for k, v in row.items()}
    cols = [d[0] for d in cur.description] if cur.description else []
    return {cols[i]: _convert(row[i]) for i in range(len(cols))}


def _is_filled(v):
    if v is None:
        return False
    if isinstance(v, str):
        return v.strip() != ''
    return True


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action')
    conn = None
    try:
        conn = _connect()
        _init(conn)
        cur = conn.cursor()
        try:
            if action == 'create_user':
                email = inputs.get('email')
                password_hash = inputs.get('password_hash')
                if email is None or password_hash is None:
                    return {'error': 'missing_fields'}
                try:
                    cur.execute("INSERT INTO users (email, password_hash, profile_filled) VALUES (%s, %s, false) RETURNING id, email, profile_filled, created_at, updated_at", (email, password_hash))
                except Exception as e:
                    conn.rollback()
                    msg = str(e).lower()
                    if 'unique' in msg or 'duplicate' in msg:
                        return {'error': 'duplicate_email'}
                    raise
                row = _fetchone_dict(cur)
                conn.commit()
                return {'id': int(row['id']), 'email': row['email'], 'profile_filled': bool(row['profile_filled']), 'created_at': str(row['created_at']), 'updated_at': str(row['updated_at'])}
            elif action == 'get_user_by_email':
                email = inputs.get('email')
                cur.execute("SELECT id, email, password_hash, first_name, last_name, age, nickname, profile_filled, created_at, updated_at FROM users WHERE email = %s", (email,))
                row = _fetchone_dict(cur)
                if row is None:
                    return {'error': 'not_found'}
                return {'id': int(row['id']), 'email': row['email'], 'password_hash': row['password_hash'], 'first_name': row.get('first_name'), 'last_name': row.get('last_name'), 'age': (int(row['age']) if row.get('age') is not None else None), 'nickname': row.get('nickname'), 'profile_filled': bool(row['profile_filled']), 'created_at': str(row['created_at']), 'updated_at': str(row['updated_at'])}
            elif action == 'get_user_by_id':
                uid = inputs.get('id')
                cur.execute("SELECT id, email, password_hash, first_name, last_name, age, nickname, profile_filled, created_at, updated_at FROM users WHERE id = %s", (uid,))
                row = _fetchone_dict(cur)
                if row is None:
                    return {'error': 'not_found'}
                return {'id': int(row['id']), 'email': row['email'], 'password_hash': row['password_hash'], 'first_name': row.get('first_name'), 'last_name': row.get('last_name'), 'age': (int(row['age']) if row.get('age') is not None else None), 'nickname': row.get('nickname'), 'profile_filled': bool(row['profile_filled']), 'created_at': str(row['created_at']), 'updated_at': str(row['updated_at'])}
            elif action == 'update_profile':
                uid = inputs.get('id')
                cur.execute("SELECT id, email, first_name, last_name, age, nickname, profile_filled, created_at, updated_at FROM users WHERE id = %s", (uid,))
                existing = _fetchone_dict(cur)
                if existing is None:
                    return {'error': 'not_found'}
                allowed = ['first_name', 'last_name', 'age', 'nickname']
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
                sql = "UPDATE users SET " + ', '.join(set_parts) + " WHERE id = %s RETURNING id, email, first_name, last_name, age, nickname, profile_filled, created_at, updated_at"
                cur.execute(sql, tuple(params))
                row = _fetchone_dict(cur)
                conn.commit()
                if row is None:
                    return {'error': 'not_found'}
                return {'id': int(row['id']), 'email': row['email'], 'first_name': row.get('first_name'), 'last_name': row.get('last_name'), 'age': (int(row['age']) if row.get('age') is not None else None), 'nickname': row.get('nickname'), 'profile_filled': bool(row['profile_filled']), 'created_at': str(row['created_at']), 'updated_at': str(row['updated_at'])}
            elif action == 'update_password_hash':
                uid = inputs.get('id')
                password_hash = inputs.get('password_hash')
                cur.execute("UPDATE users SET password_hash = %s, updated_at = now() WHERE id = %s RETURNING id, updated_at", (password_hash, uid))
                row = _fetchone_dict(cur)
                if row is None:
                    conn.rollback()
                    return {'error': 'not_found'}
                conn.commit()
                return {'id': int(row['id']), 'updated_at': str(row['updated_at'])}
            elif action == 'delete_user':
                uid = inputs.get('id')
                cur.execute("DELETE FROM users WHERE id = %s", (uid,))
                deleted = cur.rowcount > 0 if cur.rowcount is not None else False
                conn.commit()
                return {'deleted': bool(deleted)}
            else:
                return {'error': 'unknown_action'}
        finally:
            try:
                cur.close()
            except Exception:
                pass
    except Exception as e:
        try:
            if conn is not None:
                conn.rollback()
        except Exception:
            pass
        return {'error': str(e)}
    finally:
        try:
            if conn is not None:
                conn.close()
        except Exception:
            pass
