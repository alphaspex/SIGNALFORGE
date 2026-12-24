import os
import sqlite3
from datetime import datetime, timezone


def _db_path():
    return os.environ.get('DB_PATH') or 'projects.db'


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _init(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, created_at TEXT NOT NULL)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_projects_created_at_id ON projects (created_at, id)')
    conn.commit()


def _row_to_project(row):
    if row is None:
        return None
    return {'id': int(row['id']), 'name': row['name'], 'created_at': row['created_at']}


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action')
    try:
        if action == 'init_table':
            conn = _connect()
            try:
                _init(conn)
            finally:
                conn.close()
            return {}
        elif action == 'create_project':
            name = inputs.get('name')
            if name is None or not isinstance(name, str) or not name.strip():
                return {'id': 0, 'project': None, 'error': 'name is required and must be non-empty'}
            name = name.strip()
            created_at = inputs.get('created_at')
            if created_at is None or (isinstance(created_at, str) and not created_at.strip()):
                created_at = datetime.now(timezone.utc).isoformat()
            else:
                created_at = str(created_at)
            conn = _connect()
            try:
                _init(conn)
                cur = conn.execute('INSERT INTO projects (name, created_at) VALUES (?, ?)', (name, created_at))
                conn.commit()
                new_id = int(cur.lastrowid)
                row = conn.execute('SELECT id, name, created_at FROM projects WHERE id = ?', (new_id,)).fetchone()
                project = _row_to_project(row)
                return {'id': new_id, 'project': project}
            except Exception as exc:
                conn.rollback()
                return {'id': 0, 'project': None, 'error': str(exc)}
            finally:
                conn.close()
        elif action == 'get_project_by_id':
            pid = inputs.get('id')
            if pid is None:
                return {'found': False, 'project': None, 'error': 'id is required'}
            try:
                pid_int = int(pid)
            except Exception:
                return {'found': False, 'project': None, 'error': 'id must be an integer'}
            conn = _connect()
            try:
                _init(conn)
                row = conn.execute('SELECT id, name, created_at FROM projects WHERE id = ?', (pid_int,)).fetchone()
                if row is None:
                    return {'found': False, 'project': None}
                return {'found': True, 'project': _row_to_project(row)}
            finally:
                conn.close()
        elif action == 'list_projects':
            conn = _connect()
            try:
                _init(conn)
                rows = conn.execute('SELECT id, name, created_at FROM projects ORDER BY id ASC').fetchall()
                projects = [_row_to_project(r) for r in rows]
                return {'projects': projects}
            finally:
                conn.close()
        else:
            return {'error': 'unknown action: ' + str(action)}
    except Exception as exc:
        return {'error': str(exc)}
