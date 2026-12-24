import os
import sqlite3


def _db_path():
    return os.environ.get('DB_PATH') or 'tasks.db'


def _connect():
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, project_id INTEGER NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','doing','done')), assignee_id INTEGER NULL, due_date TEXT NULL, version INTEGER NOT NULL DEFAULT 1)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_project_id ON tasks(project_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_assignee_id ON tasks(assignee_id)")
    conn.commit()


def _row_to_task(row):
    if row is None:
        return None
    return {
        'id': row['id'],
        'project_id': row['project_id'],
        'title': row['title'],
        'description': row['description'],
        'status': row['status'],
        'assignee_id': row['assignee_id'],
        'due_date': row['due_date'],
        'version': row['version'],
    }


def _valid_status(s):
    return s in ('todo', 'doing', 'done')


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = transport.get('action') or inputs.get('action')
    conn = _connect()
    try:
        _init(conn)
        if action == 'init_table':
            return {}
        elif action == 'create_task':
            project_id = inputs.get('project_id')
            title = inputs.get('title')
            if title is None or str(title).strip() == '':
                return {'id': None, 'task': None, 'error': 'title is required'}
            title = str(title).strip()
            description = inputs.get('description')
            if description is None:
                description = ''
            status = inputs.get('status')
            if status is None:
                status = 'todo'
            if not _valid_status(status):
                return {'id': None, 'task': None, 'error': 'invalid status'}
            assignee_id = inputs.get('assignee_id')
            due_date = inputs.get('due_date')
            cur = conn.execute("INSERT INTO tasks(project_id, title, description, status, assignee_id, due_date, version) VALUES (?, ?, ?, ?, ?, ?, 1)", (project_id, title, description, status, assignee_id, due_date))
            conn.commit()
            new_id = cur.lastrowid
            row = conn.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (new_id,)).fetchone()
            return {'id': new_id, 'task': _row_to_task(row)}
        elif action == 'get_task_by_id':
            tid = inputs.get('id')
            row = conn.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (tid,)).fetchone()
            if row is None:
                return {'found': False, 'task': None}
            return {'found': True, 'task': _row_to_task(row)}
        elif action == 'list_tasks_by_project':
            project_id = inputs.get('project_id')
            rows = conn.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE project_id = ? ORDER BY id ASC", (project_id,)).fetchall()
            tasks = [_row_to_task(r) for r in rows]
            return {'tasks': tasks}
        elif action == 'update_task':
            tid = inputs.get('id')
            version = inputs.get('version')
            if 'title' in inputs and inputs.get('title') is not None:
                if str(inputs.get('title')).strip() == '':
                    return {'found': False, 'updated': False, 'task': None, 'error': 'title must be non-empty'}
            if 'status' in inputs and inputs.get('status') is not None:
                if not _valid_status(inputs.get('status')):
                    return {'found': False, 'updated': False, 'task': None, 'error': 'invalid status'}
            set_parts = []
            params = []
            if 'title' in inputs:
                set_parts.append('title = ?')
                params.append(str(inputs.get('title')).strip() if inputs.get('title') is not None else inputs.get('title'))
            if 'description' in inputs:
                set_parts.append('description = ?')
                params.append(inputs.get('description') if inputs.get('description') is not None else '')
            if 'status' in inputs:
                set_parts.append('status = ?')
                params.append(inputs.get('status'))
            if 'assignee_id' in inputs:
                set_parts.append('assignee_id = ?')
                params.append(inputs.get('assignee_id'))
            if 'due_date' in inputs:
                set_parts.append('due_date = ?')
                params.append(inputs.get('due_date'))
            set_parts.append('version = version + 1')
            sql = 'UPDATE tasks SET ' + ', '.join(set_parts) + ' WHERE id = ? AND version = ?'
            params.append(tid)
            params.append(version)
            cur = conn.execute(sql, tuple(params))
            conn.commit()
            if cur.rowcount == 0:
                existing = conn.execute("SELECT id FROM tasks WHERE id = ?", (tid,)).fetchone()
                if existing is None:
                    return {'found': False, 'updated': False, 'task': None}
                return {'found': True, 'updated': False, 'task': None}
            row = conn.execute("SELECT id, project_id, title, description, status, assignee_id, due_date, version FROM tasks WHERE id = ?", (tid,)).fetchone()
            return {'found': True, 'updated': True, 'task': _row_to_task(row)}
        elif action == 'delete_task':
            tid = inputs.get('id')
            cur = conn.execute("DELETE FROM tasks WHERE id = ?", (tid,))
            conn.commit()
            deleted = cur.rowcount > 0
            return {'deleted': deleted, 'found': deleted}
        elif action == 'unassign_tasks_for_user':
            project_id = inputs.get('project_id')
            assignee_id = inputs.get('assignee_id')
            cur = conn.execute("UPDATE tasks SET assignee_id = NULL, version = version + 1 WHERE project_id = ? AND assignee_id = ?", (project_id, assignee_id))
            conn.commit()
            return {'updated': cur.rowcount}
        else:
            return {'error': 'unknown action'}
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        return {'error': str(e)}
    finally:
        conn.close()
