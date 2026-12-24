import os
import sqlite3


def _db_path():
    path = os.environ.get('DB_PATH')
    if path:
        return path
    try:
        base = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base = os.getcwd()
    return os.path.join(base, 'memberships.db')


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS memberships (user_id INTEGER NOT NULL, project_id INTEGER NOT NULL, PRIMARY KEY (user_id, project_id))')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memberships_project_id ON memberships (project_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memberships_user_id ON memberships (user_id)')
    conn.commit()


def _valid_id(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _exists(conn, user_id, project_id):
    cur = conn.execute('SELECT user_id, project_id FROM memberships WHERE user_id = ? AND project_id = ?', (user_id, project_id))
    row = cur.fetchone()
    return row is not None


def _membership(row):
    return {'user_id': int(row['user_id']), 'project_id': int(row['project_id'])}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    if action == 'init_table':
        conn = _connect()
        try:
            _ensure_schema(conn)
            return {}
        finally:
            conn.close()
    elif action == 'add_membership':
        user_id = inputs.get('user_id')
        project_id = inputs.get('project_id')
        if not _valid_id(user_id) or not _valid_id(project_id):
            return {'added': False, 'found': False, 'error': 'user_id and project_id must be positive ints'}
        conn = _connect()
        try:
            _ensure_schema(conn)
            cur = conn.execute('INSERT OR IGNORE INTO memberships (user_id, project_id) VALUES (?, ?)', (user_id, project_id))
            added = cur.rowcount > 0
            conn.commit()
            found = _exists(conn, user_id, project_id)
            return {'added': added, 'found': found}
        finally:
            conn.close()
    elif action == 'remove_membership':
        user_id = inputs.get('user_id')
        project_id = inputs.get('project_id')
        if not _valid_id(user_id) or not _valid_id(project_id):
            return {'deleted': False, 'found': False, 'error': 'user_id and project_id must be positive ints'}
        conn = _connect()
        try:
            _ensure_schema(conn)
            existed = _exists(conn, user_id, project_id)
            cur = conn.execute('DELETE FROM memberships WHERE user_id = ? AND project_id = ?', (user_id, project_id))
            deleted = cur.rowcount > 0
            conn.commit()
            return {'deleted': deleted, 'found': existed}
        finally:
            conn.close()
    elif action == 'get_membership':
        user_id = inputs.get('user_id')
        project_id = inputs.get('project_id')
        if not _valid_id(user_id) or not _valid_id(project_id):
            return {'found': False, 'membership': None, 'error': 'user_id and project_id must be positive ints'}
        conn = _connect()
        try:
            _ensure_schema(conn)
            cur = conn.execute('SELECT user_id, project_id FROM memberships WHERE user_id = ? AND project_id = ?', (user_id, project_id))
            row = cur.fetchone()
            if row is None:
                return {'found': False, 'membership': None}
            return {'found': True, 'membership': _membership(row)}
        finally:
            conn.close()
    elif action == 'list_project_ids_for_user':
        user_id = inputs.get('user_id')
        if not _valid_id(user_id):
            return {'project_ids': [], 'memberships': [], 'error': 'user_id must be a positive int'}
        conn = _connect()
        try:
            _ensure_schema(conn)
            cur = conn.execute('SELECT user_id, project_id FROM memberships WHERE user_id = ? ORDER BY project_id ASC', (user_id,))
            rows = cur.fetchall()
            memberships = [_membership(r) for r in rows]
            project_ids = [m['project_id'] for m in memberships]
            return {'project_ids': project_ids, 'memberships': memberships}
        finally:
            conn.close()
    elif action == 'list_user_ids_for_project':
        project_id = inputs.get('project_id')
        if not _valid_id(project_id):
            return {'user_ids': [], 'memberships': [], 'error': 'project_id must be a positive int'}
        conn = _connect()
        try:
            _ensure_schema(conn)
            cur = conn.execute('SELECT user_id, project_id FROM memberships WHERE project_id = ? ORDER BY user_id ASC', (project_id,))
            rows = cur.fetchall()
            memberships = [_membership(r) for r in rows]
            user_ids = [m['user_id'] for m in memberships]
            return {'user_ids': user_ids, 'memberships': memberships}
        finally:
            conn.close()
    elif action == 'list_memberships_for_project':
        project_id = inputs.get('project_id')
        if not _valid_id(project_id):
            return {'memberships': [], 'user_ids': [], 'error': 'project_id must be a positive int'}
        conn = _connect()
        try:
            _ensure_schema(conn)
            cur = conn.execute('SELECT user_id, project_id FROM memberships WHERE project_id = ? ORDER BY user_id ASC', (project_id,))
            rows = cur.fetchall()
            memberships = [_membership(r) for r in rows]
            user_ids = [m['user_id'] for m in memberships]
            return {'memberships': memberships, 'user_ids': user_ids}
        finally:
            conn.close()
    else:
        return {'error': 'unknown action'}
