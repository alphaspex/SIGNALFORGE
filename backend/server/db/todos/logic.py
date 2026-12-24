# Testament: Table todos - id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)), created_at TEXT NOT NULL. Index idx_todos_created_at_id on (created_at DESC, id DESC). Actions: init_table/init_db, list_todos, create_todo, get_todo, update_todo, delete_todo. All SQL parameterized with ? placeholders, transactions via context managers, connections closed. done serialized as JSON boolean. DB path from TODOS_DB_PATH or DB_PATH env, fallback server/db/todos/todos.db. No cross-table SQL, no HTTP.
import os
import sqlite3
from datetime import datetime, timezone


def _db_path():
    path = os.environ.get('TODOS_DB_PATH') or os.environ.get('DB_PATH')
    if path:
        return path
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, 'todos.db')


def _connect():
    path = _db_path()
    if path != ':memory:':
        directory = os.path.dirname(os.path.abspath(path))
        if directory:
            os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = _connect()
    try:
        with conn:
            conn.execute('CREATE TABLE IF NOT EXISTS todos (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)), created_at TEXT NOT NULL)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_todos_created_at_id ON todos(created_at DESC, id DESC)')
    finally:
        conn.close()


def _serialize(row):
    if row is None:
        return None
    return {'id': int(row['id']), 'title': str(row['title']), 'done': True if int(row['done']) == 1 else False, 'created_at': str(row['created_at'])}


def _parse_id(value):
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_done(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value in (0, 1):
            return bool(value)
        return None
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ('true', '1', 'yes'):
            return True
        if lowered in ('false', '0', 'no'):
            return False
    return None


def _payload(inputs):
    data = {}
    if isinstance(inputs, dict):
        data.update(inputs)
        nested = inputs.get('payload')
        if isinstance(nested, dict):
            merged = dict(nested)
            merged.update({k: v for k, v in inputs.items() if k != 'payload'})
            data = merged
    return data


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action') or 'list_todos'
    data = _payload(inputs)
    try:
        init_db()
    except Exception as exc:
        return {'success': False, 'error': str(exc), 'action': action}
    if action in ('init_table', 'init_db', 'init'):
        return {'success': True, 'action': action, 'table': 'todos'}
    if action == 'list_todos':
        conn = _connect()
        try:
            with conn:
                cursor = conn.execute('SELECT id, title, done, created_at FROM todos ORDER BY created_at DESC, id DESC')
                rows = [_serialize(r) for r in cursor.fetchall()]
            return {'success': True, 'action': action, 'todos': rows, 'rows': rows, 'data': rows}
        finally:
            conn.close()
    if action == 'create_todo':
        title_raw = data.get('title')
        if not isinstance(title_raw, str) or not title_raw.strip():
            return {'success': False, 'error': 'title must be a non-empty string', 'action': action, 'todo': None}
        title = title_raw.strip()
        created_at = data.get('created_at')
        if not isinstance(created_at, str) or not created_at.strip():
            created_at = datetime.now(timezone.utc).isoformat()
        else:
            created_at = created_at.strip()
        conn = _connect()
        try:
            with conn:
                cursor = conn.execute('INSERT INTO todos (title, done, created_at) VALUES (?, ?, ?)', (title, 0, created_at))
                new_id = cursor.lastrowid
                row_cursor = conn.execute('SELECT id, title, done, created_at FROM todos WHERE id = ?', (new_id,))
                row = row_cursor.fetchone()
            todo = _serialize(row)
            return {'success': True, 'action': action, 'todo': todo, 'row': todo, 'id': todo['id'] if todo else new_id, 'data': todo}
        finally:
            conn.close()
    if action == 'get_todo':
        todo_id = _parse_id(data.get('id'))
        if todo_id is None:
            return {'success': False, 'error': 'id must be an integer', 'action': action, 'todo': None, 'found': False}
        conn = _connect()
        try:
            with conn:
                cursor = conn.execute('SELECT id, title, done, created_at FROM todos WHERE id = ?', (todo_id,))
                row = cursor.fetchone()
            todo = _serialize(row)
            if todo is None:
                return {'success': False, 'error': 'not_found', 'action': action, 'todo': None, 'row': None, 'found': False, 'id': todo_id}
            return {'success': True, 'action': action, 'todo': todo, 'row': todo, 'found': True, 'data': todo}
        finally:
            conn.close()
    if action == 'update_todo':
        todo_id = _parse_id(data.get('id'))
        if todo_id is None:
            return {'success': False, 'error': 'id must be an integer', 'action': action, 'todo': None, 'found': False}
        done_value = _parse_done(data.get('done'))
        if done_value is None:
            return {'success': False, 'error': 'done must be a boolean', 'action': action, 'todo': None, 'found': False}
        conn = _connect()
        try:
            with conn:
                cursor = conn.execute('UPDATE todos SET done = ? WHERE id = ?', (1 if done_value else 0, todo_id))
                if cursor.rowcount == 0:
                    return {'success': False, 'error': 'not_found', 'action': action, 'todo': None, 'row': None, 'found': False, 'id': todo_id}
                row_cursor = conn.execute('SELECT id, title, done, created_at FROM todos WHERE id = ?', (todo_id,))
                row = row_cursor.fetchone()
            todo = _serialize(row)
            return {'success': True, 'action': action, 'todo': todo, 'row': todo, 'found': True, 'data': todo}
        finally:
            conn.close()
    if action == 'delete_todo':
        todo_id = _parse_id(data.get('id'))
        if todo_id is None:
            return {'success': False, 'error': 'id must be an integer', 'action': action, 'deleted': False, 'found': False}
        conn = _connect()
        try:
            with conn:
                cursor = conn.execute('DELETE FROM todos WHERE id = ?', (todo_id,))
                deleted = cursor.rowcount > 0
            if not deleted:
                return {'success': False, 'error': 'not_found', 'action': action, 'deleted': False, 'found': False, 'id': todo_id}
            return {'success': True, 'action': action, 'deleted': True, 'found': True, 'id': todo_id, 'data': {'id': todo_id, 'deleted': True}}
        finally:
            conn.close()
    return {'success': False, 'error': 'unknown action: ' + str(action), 'action': action}
