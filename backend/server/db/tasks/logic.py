import os
import json
import math
import sqlite3
from datetime import datetime, timezone

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/artifact_create_ops', 'operations/dashboard_ops', 'operations/export_ops', 'operations/import_ops', 'operations/reset_ops', 'operations/run_event_create_ops', 'operations/search_ops', 'operations/task_create_ops', 'operations/task_delete_ops', 'operations/task_detail_ops', 'operations/task_list_ops']
RULES = ['tags_stored_as_json_string', 'ops_enforces_limits_and_enums']

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'backlog', priority TEXT NOT NULL DEFAULT 'medium', tags TEXT NOT NULL DEFAULT '[]', due_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON tasks(priority);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at);
"""

_CONN = None
_CONN_PATH = None

def _get_conn(transport):
    global _CONN, _CONN_PATH
    if isinstance(transport, dict):
        for k in ('connection', 'conn', 'db_conn', 'db_connection'):
            c = transport.get(k)
            if c is not None:
                c.row_factory = sqlite3.Row
                c.executescript(_SCHEMA)
                c.commit()
                return c
    DB_FILE = os.environ.get('DB_FILE','/tmp/agent-ops/agent_ops.db')
    if _CONN is not None and _CONN_PATH == DB_FILE:
        _CONN.executescript(_SCHEMA)
        _CONN.commit()
        return _CONN
    os.makedirs(os.path.dirname(DB_FILE) or '.', exist_ok=True)
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    conn.commit()
    _CONN = conn
    _CONN_PATH = DB_FILE
    return conn

def _row_to_dict(row):
    if row is None:
        return None
    return {'id': row['id'], 'title': row['title'], 'description': row['description'], 'status': row['status'], 'priority': row['priority'], 'tags': row['tags'], 'due_at': row['due_at'], 'created_at': row['created_at'], 'updated_at': row['updated_at']}

def _fetch(conn, task_id):
    cur = conn.execute('SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM tasks WHERE id = ?', (task_id,))
    row = cur.fetchone()
    return _row_to_dict(row) if row else None

def _vals(inputs):
    created_at = inputs.get('created_at')
    due_at = inputs.get('due_at')
    if due_at == '':
        due_at = None
    updated_at = inputs.get('updated_at')
    if updated_at is None or updated_at == '':
        updated_at = created_at
    return (inputs.get('title'), inputs.get('description') or '', inputs.get('status') or 'backlog', inputs.get('priority') or 'medium', inputs.get('tags_json') or '[]', due_at, created_at, updated_at)

def handle(inputs, transport=None):
    if inputs is None:
        inputs = {}
    if isinstance(inputs, dict) and isinstance(inputs.get('inputs'), dict):
        inputs = inputs['inputs']
    if transport is None:
        transport = {}
    action = inputs.get('action') or (transport.get('action') if isinstance(transport, dict) else None)
    conn = _get_conn(transport)
    if action == 'create_task':
        v = _vals(inputs)
        with conn:
            cur = conn.execute('INSERT INTO tasks (title, description, status, priority, tags, due_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', v)
            new_id = cur.lastrowid
        return {'task': _fetch(conn, new_id)}
    if action == 'insert_with_id':
        v = _vals(inputs)
        with conn:
            conn.execute('INSERT INTO tasks (id, title, description, status, priority, tags, due_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', (inputs.get('id'),) + v)
        return {'task': _fetch(conn, inputs.get('id'))}
    if action == 'get_task':
        return {'task': _fetch(conn, inputs.get('id'))}
    if action == 'update_task':
        task_id = inputs.get('id')
        existing = _fetch(conn, task_id)
        if existing is None:
            return {'task': None}
        clauses, params = [], []
        for ik, col in [('title', 'title'), ('description', 'description'), ('status', 'status'), ('priority', 'priority'), ('tags_json', 'tags'), ('due_at', 'due_at')]:
            if ik in inputs:
                clauses.append(col + ' = ?')
                params.append(inputs.get(ik))
        ua = inputs.get('updated_at')
        if isinstance(ua, str) and ua != '':
            clauses.append('updated_at = ?')
            params.append(ua)
        if clauses:
            params.append(task_id)
            with conn:
                conn.execute('UPDATE tasks SET ' + ', '.join(clauses) + ' WHERE id = ?', tuple(params))
        return {'task': _fetch(conn, task_id)}
    if action == 'delete_task':
        with conn:
            cur = conn.execute('DELETE FROM tasks WHERE id = ?', (inputs.get('id'),))
            deleted = cur.rowcount > 0
        return {'deleted': bool(deleted)}
    if action == 'count_tasks':
        return {'count': int(conn.execute('SELECT COUNT(*) AS c FROM tasks').fetchone()['c'])}
    if action == 'count_by_status':
        counts = {r['status']: int(r['c']) for r in conn.execute('SELECT status, COUNT(*) AS c FROM tasks GROUP BY status').fetchall()}
        return {'counts': counts}
    if action == 'list_tasks':
        try:
            page = int(inputs.get('page', 1))
        except Exception:
            page = 1
        if page < 1:
            page = 1
        try:
            page_size = int(inputs.get('page_size', 50))
        except Exception:
            page_size = 50
        if page_size < 1:
            page_size = 50
        where, params = [], []
        q = inputs.get('q')
        if q is not None:
            where.append("(LOWER(title) LIKE '%'||LOWER(?)||'%' OR LOWER(description) LIKE '%'||LOWER(?)||'%' OR LOWER(tags) LIKE '%'||LOWER(?)||'%')")
            params.extend([q, q, q])
        if inputs.get('status') is not None:
            where.append('status = ?')
            params.append(inputs.get('status'))
        if inputs.get('priority') is not None:
            where.append('priority = ?')
            params.append(inputs.get('priority'))
        ds = inputs.get('due_state')
        if ds == 'overdue':
            where.append("due_at IS NOT NULL AND due_at < datetime('now') AND status NOT IN ('done','cancelled')")
        elif ds == 'today':
            where.append("due_at IS NOT NULL AND date(due_at) = date('now')")
        elif ds == 'upcoming':
            where.append("due_at IS NOT NULL AND date(due_at) > date('now')")
        elif ds == 'none':
            where.append('due_at IS NULL')
        sort_map = {'updated_desc': 'updated_at DESC, id DESC', 'created_desc': 'created_at DESC, id DESC', 'due_at_asc': '(due_at IS NULL) ASC, due_at ASC, id ASC', 'priority': "CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 ELSE 4 END ASC, updated_at DESC, id DESC"}
        order_by = sort_map.get(inputs.get('sort') or 'updated_desc', sort_map['updated_desc'])
        where_sql = (' WHERE ' + ' AND '.join(where)) if where else ''
        tag_sub = inputs.get('tag_json_substr')
        if tag_sub is not None:
            rows = [_row_to_dict(r) for r in conn.execute('SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM tasks' + where_sql + ' ORDER BY ' + order_by, tuple(params)).fetchall()]
            filtered = []
            for r in rows:
                try:
                    parsed = json.loads(r['tags']) if r['tags'] is not None else []
                except Exception:
                    parsed = []
                if isinstance(parsed, list) and tag_sub in parsed:
                    filtered.append(r)
            total = len(filtered)
            pages = int(math.ceil(total / page_size)) if total > 0 else 0
            start = (page - 1) * page_size
            return {'items': filtered[start:start + page_size], 'page': int(page), 'page_size': int(page_size), 'pages': int(pages), 'total': int(total)}
        total = int(conn.execute('SELECT COUNT(*) AS c FROM tasks' + where_sql, tuple(params)).fetchone()['c'])
        pages = int(math.ceil(total / page_size)) if total > 0 else 0
        offset = (page - 1) * page_size
        items = [_row_to_dict(r) for r in conn.execute('SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM tasks' + where_sql + ' ORDER BY ' + order_by + ' LIMIT ? OFFSET ?', tuple(params + [page_size, offset])).fetchall()]
        return {'items': items, 'page': int(page), 'page_size': int(page_size), 'pages': int(pages), 'total': int(total)}
    if action == 'search_tasks':
        try:
            limit = int(inputs.get('limit', 50))
        except Exception:
            limit = 50
        q = inputs.get('q')
        items = [_row_to_dict(r) for r in conn.execute("SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM tasks WHERE (LOWER(title) LIKE '%'||LOWER(?)||'%' OR LOWER(description) LIKE '%'||LOWER(?)||'%' OR LOWER(tags) LIKE '%'||LOWER(?)||'%') ORDER BY updated_at DESC, id DESC LIMIT ?", (q, q, q, limit)).fetchall()]
        return {'items': items}
    if action == 'list_all':
        return {'items': [_row_to_dict(r) for r in conn.execute('SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM tasks ORDER BY id ASC').fetchall()]}
    if action == 'clear_all':
        with conn:
            cur = conn.execute('DELETE FROM tasks')
            cleared = cur.rowcount
        return {'cleared': int(cleared) if cleared is not None and cleared >= 0 else 0}
    if action == 'metrics_for_dashboard':
        now_iso = inputs.get('now_iso')
        start_iso = inputs.get('start_of_day_iso')
        if not now_iso:
            now_iso = datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')
        if not start_iso:
            start_iso = now_iso[:10] + 'T00:00:00Z' if len(now_iso) >= 10 else now_iso
        open_tasks = int(conn.execute("SELECT COUNT(*) AS c FROM tasks WHERE status NOT IN ('done','cancelled')").fetchone()['c'])
        in_progress = int(conn.execute('SELECT COUNT(*) AS c FROM tasks WHERE status = ?', ('in_progress',)).fetchone()['c'])
        blocked = int(conn.execute('SELECT COUNT(*) AS c FROM tasks WHERE status = ?', ('blocked',)).fetchone()['c'])
        completed_today = int(conn.execute('SELECT COUNT(*) AS c FROM tasks WHERE status = ? AND updated_at >= ? AND updated_at <= ?', ('done', start_iso, now_iso)).fetchone()['c'])
        counts = {r['status']: int(r['c']) for r in conn.execute('SELECT status, COUNT(*) AS c FROM tasks GROUP BY status').fetchall()}
        return {'open_tasks': open_tasks, 'in_progress': in_progress, 'blocked': blocked, 'completed_today': completed_today, 'counts': counts}
    return {'error': 'unknown_action'}
