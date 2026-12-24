import os
import sqlite3


def _db_path():
    path = os.environ.get('DB_PATH')
    if path:
        return path
    url = os.environ.get('DATABASE_URL')
    if url and url.startswith('sqlite:///'):
        return url[len('sqlite:///'):]
    if url and url.startswith('sqlite://'):
        return url[len('sqlite://'):]
    return 'app.db'


def _connect():
    path = _db_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS sessions (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id), token_hash TEXT NOT NULL UNIQUE, expires_at TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_token_hash ON sessions(token_hash)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)")
    conn.commit()


def _row_to_dict(row):
    if row is None:
        return None
    return {
        'id': row['id'],
        'user_id': row['user_id'],
        'token_hash': row['token_hash'],
        'expires_at': row['expires_at'],
        'created_at': row['created_at'],
    }


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    effective = dict(inputs)
    for _key in ('body', 'data', 'params', 'request'):
        _nested = inputs.get(_key)
        if isinstance(_nested, dict):
            effective.update(_nested)
    transport_effective = dict(transport)
    for _key in ('body', 'data', 'params', 'request'):
        _nested = transport.get(_key)
        if isinstance(_nested, dict):
            transport_effective.update(_nested)
            effective.update(_nested)
    action = transport.get('action') or transport_effective.get('action') or effective.get('action') or 'init_table'
    for _key in ('action', 'body', 'data', 'params', 'request'):
        effective.pop(_key, None)
    inputs = effective
    conn = _connect()
    try:
        _init_db(conn)
        if action == 'init_table':
            return {'ok': True, 'table': 'sessions'}
        if action == 'create_session':
            user_id = inputs.get('user_id')
            token_hash = inputs.get('token_hash')
            expires_at = inputs.get('expires_at')
            if user_id is None or not token_hash or not expires_at:
                return {'error': 'user_id, token_hash and expires_at are required', 'session': None, 'id': None}
            try:
                with conn:
                    cursor = conn.execute("INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (?, ?, ?)", (user_id, token_hash, expires_at))
                    new_id = cursor.lastrowid
            except sqlite3.IntegrityError as exc:
                return {'error': str(exc), 'session': None, 'id': None}
            row = conn.execute("SELECT id, user_id, token_hash, expires_at, created_at FROM sessions WHERE id = ?", (new_id,)).fetchone()
            session = _row_to_dict(row)
            return {'ok': True, 'success': True, 'id': new_id, 'session': session, 'row': session, 'data': session}
        if action == 'get_by_token_hash':
            token_hash = inputs.get('token_hash')
            if not token_hash:
                return {'session': None, 'row': None, 'data': None}
            row = conn.execute("SELECT id, user_id, token_hash, expires_at, created_at FROM sessions WHERE token_hash = ?", (token_hash,)).fetchone()
            session = _row_to_dict(row)
            return {'session': session, 'row': session, 'data': session}
        if action == 'delete_by_token_hash':
            token_hash = inputs.get('token_hash')
            if not token_hash:
                return {'deleted': False, 'count': 0}
            with conn:
                cursor = conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
                count = cursor.rowcount
            return {'deleted': count > 0, 'count': count, 'deleted_count': count}
        if action == 'delete_expired':
            now_iso = inputs.get('now_iso') or inputs.get('now') or inputs.get('expires_at')
            if not now_iso:
                return {'error': 'now_iso is required', 'count': 0, 'deleted_count': 0}
            with conn:
                cursor = conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now_iso,))
                count = cursor.rowcount
            return {'deleted': count > 0, 'count': count, 'deleted_count': count}
        if action == 'delete_by_user':
            user_id = inputs.get('user_id')
            if user_id is None:
                return {'error': 'user_id is required', 'count': 0, 'deleted_count': 0}
            with conn:
                cursor = conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
                count = cursor.rowcount
            return {'deleted': count > 0, 'count': count, 'deleted_count': count}
        return {'error': 'unknown action: ' + str(action)}
    finally:
        conn.close()
