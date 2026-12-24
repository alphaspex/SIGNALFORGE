import os
import sqlite3


def _db_path():
    path = os.environ.get('DB_PATH')
    if path:
        return path
    url = os.environ.get('DATABASE_URL') or ''
    if url.startswith('sqlite:///'):
        return url[len('sqlite:///'):]
    if url.startswith('sqlite://'):
        return url[len('sqlite://'):]
    return 'memberships.db'


def _connect():
    path = _db_path()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def _init_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS memberships (user_id INTEGER NOT NULL, project_id INTEGER NOT NULL, PRIMARY KEY(user_id, project_id), FOREIGN KEY(user_id) REFERENCES users(id), FOREIGN KEY(project_id) REFERENCES projects(id))')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memberships_user_id ON memberships(user_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_memberships_project_id ON memberships(project_id)')
    conn.commit()


def _to_int(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action') or 'init_table'
    conn = _connect()
    try:
        _init_schema(conn)
        if action == 'init_table':
            return {'ok': True, 'table': 'memberships'}
        if action == 'add_membership':
            user_id = _to_int(inputs.get('user_id'))
            project_id = _to_int(inputs.get('project_id'))
            if user_id is None or project_id is None:
                return {'ok': False, 'error': 'user_id and project_id are required integers'}
            cur = conn.execute('INSERT OR IGNORE INTO memberships (user_id, project_id) VALUES (?, ?)', (user_id, project_id))
            conn.commit()
            return {'ok': True, 'added': cur.rowcount > 0, 'user_id': user_id, 'project_id': project_id}
        if action == 'remove_membership':
            user_id = _to_int(inputs.get('user_id'))
            project_id = _to_int(inputs.get('project_id'))
            if user_id is None or project_id is None:
                return {'ok': False, 'error': 'user_id and project_id are required integers'}
            cur = conn.execute('DELETE FROM memberships WHERE user_id = ? AND project_id = ?', (user_id, project_id))
            conn.commit()
            return {'ok': True, 'removed': cur.rowcount > 0, 'user_id': user_id, 'project_id': project_id}
        if action == 'is_member':
            user_id = _to_int(inputs.get('user_id'))
            project_id = _to_int(inputs.get('project_id'))
            if user_id is None or project_id is None:
                return {'ok': False, 'error': 'user_id and project_id are required integers', 'is_member': False}
            cur = conn.execute('SELECT 1 FROM memberships WHERE user_id = ? AND project_id = ? LIMIT 1', (user_id, project_id))
            row = cur.fetchone()
            return {'ok': True, 'is_member': row is not None, 'user_id': user_id, 'project_id': project_id}
        if action == 'list_project_ids_for_user':
            user_id = _to_int(inputs.get('user_id'))
            if user_id is None:
                return {'ok': False, 'error': 'user_id is required integer', 'project_ids': []}
            cur = conn.execute('SELECT project_id FROM memberships WHERE user_id = ? ORDER BY project_id ASC', (user_id,))
            project_ids = [row['project_id'] for row in cur.fetchall()]
            return {'ok': True, 'user_id': user_id, 'project_ids': project_ids}
        if action in ('list_user_ids_for_project', 'list_members_for_project'):
            project_id = _to_int(inputs.get('project_id'))
            if project_id is None:
                return {'ok': False, 'error': 'project_id is required integer', 'user_ids': []}
            cur = conn.execute('SELECT user_id FROM memberships WHERE project_id = ? ORDER BY user_id ASC', (project_id,))
            user_ids = [row['user_id'] for row in cur.fetchall()]
            return {'ok': True, 'project_id': project_id, 'user_ids': user_ids}
        return {'ok': False, 'error': 'unknown action: ' + str(action)}
    except sqlite3.Error as exc:
        try:
            conn.rollback()
        except Exception:
            pass
        return {'ok': False, 'error': str(exc)}
    finally:
        conn.close()
