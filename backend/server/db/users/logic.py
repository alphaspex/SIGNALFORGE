import os
import sqlite3


class DuplicateEmailError(Exception):
    pass


def _db_path():
    return os.environ.get('DB_PATH') or os.environ.get('DATABASE_URL') or 'app.db'


def _get_conn():
    path = _db_path()
    if path != ':memory:' and not path.startswith('file:'):
        directory = os.path.dirname(os.path.abspath(path))
        if directory:
            os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_table(conn=None):
    close = False
    if conn is None:
        conn = _get_conn()
        close = True
    try:
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('admin','member')))")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
    finally:
        if close:
            conn.close()
    return True


def _row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def _unwrap(inputs):
    if not isinstance(inputs, dict):
        return {}
    merged = {}
    for key in ('body', 'data', 'params', 'request'):
        nested = inputs.get(key)
        if isinstance(nested, dict):
            for k, v in nested.items():
                if k not in merged:
                    merged[k] = v
    for k, v in inputs.items():
        merged[k] = v
    return merged


def _create_user(conn, inputs):
    inputs = _unwrap(inputs)
    name = inputs.get('name')
    email = inputs.get('email')
    password_hash = inputs.get('password_hash')
    role = inputs.get('role') or 'member'
    if not name or not isinstance(name, str) or not name.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_name', 'code': 'invalid_name', 'user': None}
    if not email or not isinstance(email, str) or not email.strip() or '@' not in email.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_email', 'code': 'invalid_email', 'user': None}
    if not password_hash or not isinstance(password_hash, str) or not password_hash.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_password_hash', 'code': 'invalid_password_hash', 'user': None}
    if role not in ('admin', 'member'):
        return {'ok': False, 'success': False, 'error': 'invalid_role', 'code': 'invalid_role', 'user': None}
    try:
        with conn:
            cursor = conn.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)", (name.strip(), email.strip(), password_hash, role))
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        message = str(exc)
        if 'UNIQUE' in message and 'email' in message:
            return {'ok': False, 'success': False, 'error': 'duplicate_email', 'code': 'duplicate_email', 'user': None}
        if 'CHECK' in message:
            return {'ok': False, 'success': False, 'error': 'invalid_role', 'code': 'invalid_role', 'user': None}
        return {'ok': False, 'success': False, 'error': 'integrity_error', 'code': 'integrity_error', 'user': None}
    row = conn.execute("SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'success': True, 'id': int(user_id), 'user': user, 'row': user, 'data': user}


def _get_by_id(conn, inputs):
    inputs = _unwrap(inputs)
    user_id = inputs.get('id')
    if user_id is None:
        user_id = inputs.get('user_id')
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        return {'ok': False, 'error': 'invalid_id', 'code': 'invalid_id', 'user': None}
    row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'user': user, 'row': user, 'data': user}


def _get_by_email(conn, inputs):
    inputs = _unwrap(inputs)
    email = inputs.get('email')
    if not email:
        return {'ok': False, 'success': False, 'error': 'invalid_email', 'code': 'invalid_email', 'user': None}
    row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ? COLLATE NOCASE", (email,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'success': True, 'user': user, 'row': user, 'data': user}


def _list_users(conn, inputs):
    rows = conn.execute("SELECT id, name, email, password_hash, role FROM users ORDER BY id ASC", ()).fetchall()
    users = [_row_to_dict(r) for r in rows]
    return {'ok': True, 'users': users, 'rows': users, 'data': users}


def _exists_by_email(conn, inputs):
    inputs = _unwrap(inputs)
    email = inputs.get('email')
    if not email:
        return {'ok': True, 'exists': False, 'result': False, 'data': False}
    row = conn.execute("SELECT 1 FROM users WHERE email = ? COLLATE NOCASE LIMIT 1", (email,)).fetchone()
    exists = row is not None
    return {'ok': True, 'exists': exists, 'result': exists, 'data': exists}


def _count_admins(conn, inputs):
    row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = ?", ('admin',)).fetchone()
    count = int(row['c']) if row is not None else 0
    return {'ok': True, 'count': count, 'result': count, 'data': count}


def _set_role(conn, inputs):
    inputs = _unwrap(inputs)
    user_id = inputs.get('id')
    if user_id is None:
        user_id = inputs.get('user_id')
    role = inputs.get('role')
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        return {'ok': False, 'error': 'invalid_id', 'code': 'invalid_id', 'user': None}
    if role not in ('admin', 'member'):
        return {'ok': False, 'error': 'invalid_role', 'code': 'invalid_role', 'user': None}
    try:
        with conn:
            cursor = conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
            if cursor.rowcount == 0:
                return {'ok': True, 'user': None, 'row': None, 'data': None}
    except sqlite3.IntegrityError:
        return {'ok': False, 'error': 'invalid_role', 'code': 'invalid_role', 'user': None}
    row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'user': user, 'row': user, 'data': user}


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    inputs = _unwrap(inputs)
    if isinstance(transport, dict):
        transport = _unwrap(transport)
    action = transport.get('action') or inputs.get('action') or 'init_table'
    conn = _get_conn()
    try:
        init_table(conn)
        if action == 'init_table' or action == 'init' or action == 'startup':
            return {'ok': True, 'table': 'users', 'data': {'table': 'users'}}
        elif action == 'create_user' or action == 'create':
            return _create_user(conn, inputs)
        elif action == 'get_by_id' or action == 'get':
            return _get_by_id(conn, inputs)
        elif action == 'get_by_email':
            return _get_by_email(conn, inputs)
        elif action == 'list_users' or action == 'list':
            return _list_users(conn, inputs)
        elif action == 'exists_by_email':
            return _exists_by_email(conn, inputs)
        elif action == 'count_admins':
            return _count_admins(conn, inputs)
        elif action == 'set_role' or action == 'update_role':
            return _set_role(conn, inputs)
        else:
            return {'ok': False, 'error': 'unknown_action', 'code': 'unknown_action', 'action': action}
    except sqlite3.IntegrityError as exc:
        message = str(exc)
        if 'UNIQUE' in message and 'email' in message:
            return {'ok': False, 'success': False, 'error': 'duplicate_email', 'code': 'duplicate_email', 'user': None}
        return {'ok': False, 'success': False, 'error': 'integrity_error', 'code': 'integrity_error'}
    except Exception as exc:
        return {'ok': False, 'error': 'db_error', 'code': 'db_error', 'message': str(exc)}
    finally:
        conn.close()
