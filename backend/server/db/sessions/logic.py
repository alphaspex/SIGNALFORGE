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
    # Audited canonical shape (framework transport['call_db']): call_db(service, action, payload) -> handle(inputs, transport) where inputs is the payload dict (flat fields or wrapped under body/data/params/request/payload) and transport is a dict carrying transport['action'] as the separate action argument; i.e. function handle(inputs, transport), arg order inputs=payload, transport={'action': action, ...}. This handler primarily supports that canonical shape and tolerates flat/wrapped variants (action in inputs, nested container action, payload wrapping) below.
    _separate_action = None
    if isinstance(transport, str):
        _separate_action = transport
        transport = {}
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    _containers = ('body', 'data', 'params', 'request', 'payload')
    effective = {}
    _nested_action = None
    for _src in (inputs, transport):
        for _key in _containers:
            _nested = _src.get(_key)
            if isinstance(_nested, dict):
                for _k2 in _containers:
                    _nested2 = _nested.get(_k2)
                    if isinstance(_nested2, dict):
                        effective.update(_nested2)
                        if _nested_action is None and _nested2.get('action'):
                            _nested_action = _nested2.get('action')
                effective.update(_nested)
                if _nested_action is None and _nested.get('action'):
                    _nested_action = _nested.get('action')
    for _src in (inputs, transport):
        for _k, _v in _src.items():
            if _k in _containers:
                continue
            if _src is transport and _k in ('call_db', 'service', 'target', 'table'):
                continue
            effective[_k] = _v
    action = _separate_action or transport.get('action') or effective.get('action') or _nested_action or 'init_table'
    for _key in ('action', 'body', 'data', 'params', 'request', 'payload'):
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
            if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
                return {'ok': False, 'success': False, 'error': 'user_id must be int > 0', 'code': 'validation_error', 'id': None, 'session': None, 'row': None, 'data': None}
            _hex = '0123456789abcdefABCDEF'
            if not isinstance(token_hash, str) or len(token_hash) != 64 or any(_c not in _hex for _c in token_hash):
                return {'ok': False, 'success': False, 'error': 'token_hash must be SHA256 hex (64 hex chars)', 'code': 'validation_error', 'id': None, 'session': None, 'row': None, 'data': None}
            if not isinstance(expires_at, str) or not expires_at:
                return {'ok': False, 'success': False, 'error': 'expires_at is required', 'code': 'validation_error', 'id': None, 'session': None, 'row': None, 'data': None}
            try:
                with conn:
                    cursor = conn.execute("INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (?, ?, ?)", (user_id, token_hash, expires_at))
                    new_id = cursor.lastrowid
            except sqlite3.IntegrityError as exc:
                return {'ok': False, 'success': False, 'error': str(exc), 'code': 'integrity_error', 'id': None, 'session': None, 'row': None, 'data': None}
            row = conn.execute("SELECT id, user_id, token_hash, expires_at, created_at FROM sessions WHERE id = ?", (new_id,)).fetchone()
            session = _row_to_dict(row)
            return {'ok': True, 'success': True, 'id': new_id, 'session': session, 'row': session, 'data': session}
        if action == 'get_by_token_hash':
            token_hash = inputs.get('token_hash')
            if not token_hash or not isinstance(token_hash, str):
                return {'ok': False, 'success': False, 'error': 'token_hash is required', 'code': 'validation_error', 'found': False, 'session': None, 'row': None, 'data': None}
            row = conn.execute("SELECT id, user_id, token_hash, expires_at, created_at FROM sessions WHERE token_hash = ?", (token_hash,)).fetchone()
            session = _row_to_dict(row)
            if session is None:
                return {'ok': True, 'success': True, 'found': False, 'session': None, 'row': None, 'data': None}
            return {'ok': True, 'success': True, 'found': True, 'session': session, 'row': session, 'data': session}
        if action == 'delete_by_token_hash':
            token_hash = inputs.get('token_hash')
            if not token_hash:
                return {'error': 'token_hash is required', 'deleted': False, 'count': 0, 'deleted_count': 0}
            with conn:
                cursor = conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))
                count = cursor.rowcount
            return {'deleted': count > 0, 'count': count, 'deleted_count': count}
        if action == 'delete_expired':
            now_iso = inputs.get('now_iso') or inputs.get('now') or inputs.get('expires_at')
            if not now_iso:
                return {'error': 'now_iso is required', 'deleted': False, 'count': 0, 'deleted_count': 0}
            with conn:
                cursor = conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now_iso,))
                count = cursor.rowcount
            return {'deleted': count > 0, 'count': count, 'deleted_count': count}
        if action == 'delete_by_user':
            user_id = inputs.get('user_id')
            if user_id is None:
                return {'error': 'user_id is required', 'deleted': False, 'count': 0, 'deleted_count': 0}
            with conn:
                cursor = conn.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
                count = cursor.rowcount
            return {'deleted': count > 0, 'count': count, 'deleted_count': count}
        return {'ok': False, 'success': False, 'error': 'unknown action: ' + str(action)}
    finally:
        conn.close()
