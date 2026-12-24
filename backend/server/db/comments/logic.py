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
    return 'comments.db'


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def _init_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS comments (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL REFERENCES tasks(id), user_id INTEGER NOT NULL REFERENCES users(id), body TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime(\'now\')))')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_comments_task_id ON comments(task_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_comments_created_at ON comments(created_at)')
    conn.commit()


def _row_to_dict(row):
    if row is None:
        return None
    return {'id': row['id'], 'task_id': row['task_id'], 'user_id': row['user_id'], 'body': row['body'], 'created_at': row['created_at']}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action') or 'init_table'
    conn = _connect()
    try:
        _init_schema(conn)
        cur = conn.cursor()
        if action == 'init_table':
            return {'ok': True, 'table': 'comments'}
        if action in ('create_comment', 'create'):
            task_id = inputs.get('task_id')
            user_id = inputs.get('user_id')
            body = inputs.get('body')
            if not _is_int(task_id):
                return {'error': 'task_id is required and must be int', 'item': None}
            if not _is_int(user_id):
                return {'error': 'user_id is required and must be int', 'item': None}
            if not isinstance(body, str) or not body.strip():
                return {'error': 'body is required and must be non-empty string', 'item': None}
            cur.execute('INSERT INTO comments (task_id, user_id, body) VALUES (?, ?, ?)', (task_id, user_id, body))
            conn.commit()
            new_id = cur.lastrowid
            cur.execute('SELECT id, task_id, user_id, body, created_at FROM comments WHERE id = ?', (new_id,))
            row = cur.fetchone()
            item = _row_to_dict(row)
            return {'item': item, 'id': new_id}
        if action in ('list_by_task', 'list'):
            task_id = inputs.get('task_id')
            if not _is_int(task_id):
                return {'error': 'task_id is required and must be int', 'items': [], 'total': 0}
            limit = inputs.get('limit', 50)
            offset = inputs.get('offset', 0)
            if not _is_int(limit):
                try:
                    limit = int(limit)
                except Exception:
                    limit = 50
            if not _is_int(offset):
                try:
                    offset = int(offset)
                except Exception:
                    offset = 0
            if limit < 1:
                limit = 1
            if limit > 200:
                limit = 200
            if offset < 0:
                offset = 0
            cur.execute('SELECT COUNT(*) AS c FROM comments WHERE task_id = ?', (task_id,))
            total_row = cur.fetchone()
            total = total_row['c'] if total_row is not None else 0
            cur.execute('SELECT id, task_id, user_id, body, created_at FROM comments WHERE task_id = ? ORDER BY created_at ASC, id ASC LIMIT ? OFFSET ?', (task_id, limit, offset))
            rows = cur.fetchall()
            items = [_row_to_dict(r) for r in rows]
            return {'items': items, 'total': total, 'limit': limit, 'offset': offset}
        if action in ('get_by_id', 'get'):
            row_id = inputs.get('id')
            if row_id is None:
                row_id = inputs.get('comment_id')
            if not _is_int(row_id):
                return {'item': None}
            cur.execute('SELECT id, task_id, user_id, body, created_at FROM comments WHERE id = ?', (row_id,))
            row = cur.fetchone()
            return {'item': _row_to_dict(row)}
        if action == 'delete_by_task':
            task_id = inputs.get('task_id')
            if not _is_int(task_id):
                return {'error': 'task_id is required and must be int', 'deleted': 0, 'count': 0}
            cur.execute('DELETE FROM comments WHERE task_id = ?', (task_id,))
            conn.commit()
            deleted = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0
            return {'deleted': deleted, 'count': deleted, 'ok': True}
        if action in ('delete_comment', 'delete'):
            row_id = inputs.get('id')
            if row_id is None:
                row_id = inputs.get('comment_id')
            if not _is_int(row_id):
                return {'error': 'id is required and must be int', 'deleted': 0, 'count': 0, 'ok': False}
            cur.execute('DELETE FROM comments WHERE id = ?', (row_id,))
            conn.commit()
            deleted = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0
            return {'deleted': deleted, 'count': deleted, 'ok': deleted > 0}
        return {'error': 'unknown action: ' + str(action)}
    except Exception as exc:
        try:
            conn.rollback()
        except Exception:
            pass
        return {'error': str(exc)}
    finally:
        conn.close()
