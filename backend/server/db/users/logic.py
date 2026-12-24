import os
import sqlite3


def _db_path():
    return os.environ.get('DB_PATH') or os.environ.get('USERS_DB_PATH') or 'users.db'


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('admin','member')))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
    conn.commit()


def _row_to_user(row):
    if row is None:
        return None
    return {
        'id': int(row['id']),
        'name': row['name'],
        'email': row['email'],
        'password_hash': row['password_hash'],
        'role': row['role'],
    }


def _normalize_email(value):
    if value is None:
        return ''
    return str(value).strip().lower()


def _clean(value):
    if value is None:
        return ''
    return str(value).strip()


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = ''
    try:
        action = transport.get('action') or inputs.get('action') or ''
    except Exception:
        action = inputs.get('action') or ''
    action = str(action).strip()

    if action == 'init_table':
        conn = _connect()
        try:
            with conn:
                _init(conn)
        finally:
            conn.close()
        return {}

    if action == 'create_user':
        name = _clean(inputs.get('name'))
        email = _normalize_email(inputs.get('email'))
        password_hash = _clean(inputs.get('password_hash'))
        role = _clean(inputs.get('role'))
        if not name:
            return {'id': None, 'user': None, 'found': False, 'error': 'name is required'}
        if not email:
            return {'id': None, 'user': None, 'found': False, 'error': 'email is required'}
        if not password_hash:
            return {'id': None, 'user': None, 'found': False, 'error': 'password_hash is required'}
        if role not in ('admin', 'member'):
            return {'id': None, 'user': None, 'found': False, 'error': 'role must be admin or member'}
        conn = _connect()
        try:
            with conn:
                _init(conn)
                try:
                    cur = conn.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)", (name, email, password_hash, role))
                    new_id = cur.lastrowid
                except sqlite3.IntegrityError:
                    return {'id': None, 'user': None, 'found': False, 'error': 'email already exists'}
                row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE id = ?", (new_id,)).fetchone()
                user = _row_to_user(row)
                return {'id': int(new_id), 'user': user, 'found': True, 'error': None}
        finally:
            conn.close()

    if action == 'get_user_by_email':
        email = _normalize_email(inputs.get('email'))
        if not email:
            return {'found': False, 'user': None}
        conn = _connect()
        try:
            with conn:
                _init(conn)
                row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone()
                user = _row_to_user(row)
                return {'found': user is not None, 'user': user}
        finally:
            conn.close()

    if action == 'get_user_by_id':
        raw_id = inputs.get('id')
        try:
            uid = int(raw_id)
        except Exception:
            return {'found': False, 'user': None}
        conn = _connect()
        try:
            with conn:
                _init(conn)
                row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE id = ?", (uid,)).fetchone()
                user = _row_to_user(row)
                return {'found': user is not None, 'user': user}
        finally:
            conn.close()

    if action == 'list_users':
        conn = _connect()
        try:
            with conn:
                _init(conn)
                rows = conn.execute("SELECT id, name, email, password_hash, role FROM users ORDER BY id ASC").fetchall()
                users = [_row_to_user(r) for r in rows]
                return {'users': users}
        finally:
            conn.close()

    if action == 'upsert_admin':
        name = _clean(inputs.get('name'))
        email = _normalize_email(inputs.get('email'))
        password_hash = _clean(inputs.get('password_hash'))
        if not name:
            return {'id': None, 'user': None, 'found': False, 'error': 'name is required'}
        if not email:
            return {'id': None, 'user': None, 'found': False, 'error': 'email is required'}
        if not password_hash:
            return {'id': None, 'user': None, 'found': False, 'error': 'password_hash is required'}
        conn = _connect()
        try:
            with conn:
                _init(conn)
                existing = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone()
                if existing is not None:
                    user = _row_to_user(existing)
                    return {'id': user['id'], 'user': user, 'found': True, 'error': None}
                try:
                    cur = conn.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)", (name, email, password_hash, 'admin'))
                    new_id = cur.lastrowid
                except sqlite3.IntegrityError:
                    row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone()
                    user = _row_to_user(row)
                    if user is not None:
                        return {'id': user['id'], 'user': user, 'found': True, 'error': None}
                    return {'id': None, 'user': None, 'found': False, 'error': 'email already exists'}
                row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE id = ?", (new_id,)).fetchone()
                user = _row_to_user(row)
                return {'id': int(new_id), 'user': user, 'found': True, 'error': None}
        finally:
            conn.close()

    return {'error': 'unknown action'}
