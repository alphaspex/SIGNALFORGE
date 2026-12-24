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
    return 'tasks.db'


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL REFERENCES projects(id), title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','doing','done')), assignee_id INTEGER NULL REFERENCES users(id), due_date TEXT NULL, version INTEGER NOT NULL DEFAULT 1)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_project_id ON tasks(project_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_assignee_id ON tasks(assignee_id)")
    conn.commit()


def _row_to_dict(row):
    if row is None:
        return None
    return dict(row)


def _escape_like(value):
    text = str(value)
    text = text.replace('\\', '\\\\')
    text = text.replace('%', '\\%')
    text = text.replace('_', '\\_')
    return text


def _get(inputs, key, default=None):
    if isinstance(inputs, dict):
        if key in inputs:
            return inputs.get(key)
        data = inputs.get('data')
        if isinstance(data, dict) and key in data:
            return data.get(key)
    return default


def _has(inputs, key):
    if isinstance(inputs, dict):
        if key in inputs:
            return True
        data = inputs.get('data')
        if isinstance(data, dict) and key in data:
            return True
    return False


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action and isinstance(inputs, dict):
        action = inputs.get('action')
    if not action:
        action = 'init_table'
    conn = _connect()
    try:
        _init(conn)
        cur = conn.cursor()
        if action == 'init_table':
            return {'ok': True, 'table': 'tasks'}
        elif action in ('create_task', 'create'):
            project_id = _get(inputs, 'project_id')
            title = _get(inputs, 'title')
            description = _get(inputs, 'description', '')
            if description is None:
                description = ''
            status = _get(inputs, 'status', 'todo')
            if status is None:
                status = 'todo'
            assignee_id = _get(inputs, 'assignee_id', None)
            due_date = _get(inputs, 'due_date', None)
            cur.execute("INSERT INTO tasks (project_id, title, description, status, assignee_id, due_date, version) VALUES (?, ?, ?, ?, ?, ?, 1)", (project_id, title, description, status, assignee_id, due_date))
            conn.commit()
            new_id = cur.lastrowid
            cur.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (new_id,))
            return _row_to_dict(cur.fetchone())
        elif action in ('get_by_id', 'get'):
            row_id = _get(inputs, 'id')
            if row_id is None:
                row_id = _get(inputs, 'task_id')
            cur.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (row_id,))
            return _row_to_dict(cur.fetchone())
        elif action in ('list_by_project', 'list'):
            project_id = _get(inputs, 'project_id')
            status = _get(inputs, 'status', None)
            assignee_id = _get(inputs, 'assignee_id', None)
            search = _get(inputs, 'search', None)
            limit = _get(inputs, 'limit', 100)
            offset = _get(inputs, 'offset', 0)
            try:
                limit = int(limit)
            except Exception:
                limit = 100
            try:
                offset = int(offset)
            except Exception:
                offset = 0
            if limit < 0:
                limit = 0
            if offset < 0:
                offset = 0
            if search is None or search == '':
                search_param = None
            else:
                search_param = '%' + _escape_like(search) + '%'
            cur.execute("SELECT COUNT(*) AS c FROM tasks WHERE project_id = ? AND (? IS NULL OR status = ?) AND (? IS NULL OR assignee_id = ?) AND (? IS NULL OR title LIKE ? ESCAPE '\\')", (project_id, status, status, assignee_id, assignee_id, search_param, search_param))
            total_row = cur.fetchone()
            total = total_row['c'] if total_row is not None else 0
            cur.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE project_id = ? AND (? IS NULL OR status = ?) AND (? IS NULL OR assignee_id = ?) AND (? IS NULL OR title LIKE ? ESCAPE '\\') ORDER BY id ASC LIMIT ? OFFSET ?", (project_id, status, status, assignee_id, assignee_id, search_param, search_param, limit, offset))
            items = [_row_to_dict(r) for r in cur.fetchall()]
            return {'items': items, 'total': total}
        elif action in ('update_with_version', 'update'):
            row_id = _get(inputs, 'id')
            expected_version = _get(inputs, 'expected_version')
            if expected_version is None:
                expected_version = _get(inputs, 'version')
            has_title = _has(inputs, 'title')
            has_description = _has(inputs, 'description')
            has_status = _has(inputs, 'status')
            has_due_date = _has(inputs, 'due_date')
            title = _get(inputs, 'title', None)
            description = _get(inputs, 'description', None)
            status = _get(inputs, 'status', None)
            assignee_id = _get(inputs, 'assignee_id', None)
            due_date = _get(inputs, 'due_date', None)
            cur.execute("UPDATE tasks SET title = CASE WHEN ? THEN ? ELSE title END, description = CASE WHEN ? THEN ? ELSE description END, status = CASE WHEN ? THEN ? ELSE status END, assignee_id = ?, due_date = CASE WHEN ? THEN ? ELSE due_date END, version = version + 1 WHERE id = ? AND version = ?", (1 if has_title else 0, title, 1 if has_description else 0, description, 1 if has_status else 0, status, assignee_id, 1 if has_due_date else 0, due_date, row_id, expected_version))
            conn.commit()
            if cur.rowcount == 0:
                return None
            cur.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (row_id,))
            return _row_to_dict(cur.fetchone())
        elif action in ('delete_task', 'delete'):
            row_id = _get(inputs, 'id')
            if row_id is None:
                row_id = _get(inputs, 'task_id')
            cur.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (row_id,))
            existing = _row_to_dict(cur.fetchone())
            cur.execute("DELETE FROM tasks WHERE id = ?", (row_id,))
            conn.commit()
            deleted = cur.rowcount > 0
            return {'deleted': deleted, 'id': row_id, 'row': existing}
        elif action == 'unassign_by_user_in_project':
            project_id = _get(inputs, 'project_id')
            user_id = _get(inputs, 'user_id')
            if user_id is None:
                user_id = _get(inputs, 'assignee_id')
            cur.execute("UPDATE tasks SET assignee_id = NULL WHERE project_id = ? AND assignee_id = ?", (project_id, user_id))
            conn.commit()
            affected = cur.rowcount if cur.rowcount is not None else 0
            return {'affected': affected, 'count': affected}
        else:
            return {'error': 'unknown action', 'action': action}
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        return {'error': str(exc)}
    except Exception as exc:
        conn.rollback()
        return {'error': str(exc)}
    finally:
        conn.close()
