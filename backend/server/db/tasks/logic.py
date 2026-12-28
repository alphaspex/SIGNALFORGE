import os
import json
import math
import sqlite3

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/artifact_create_ops', 'operations/dashboard_ops', 'operations/export_ops', 'operations/import_ops', 'operations/reset_ops', 'operations/run_event_create_ops', 'operations/search_ops', 'operations/task_create_ops', 'operations/task_delete_ops', 'operations/task_detail_ops', 'operations/task_list_ops']
RULES = ['tags_stored_as_json_string', 'ops_enforces_limits_and_enums']

_SCHEMA = """
CREATE TABLE IF NOT EXISTS main.tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog','queued','in_progress','blocked','done','cancelled')), priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low','medium','high','urgent')), tags TEXT NOT NULL DEFAULT '[]', due_at TEXT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON main.tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_priority ON main.tasks(priority);
CREATE INDEX IF NOT EXISTS idx_tasks_updated_at ON main.tasks(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_tasks_due_at ON main.tasks(due_at);
CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON main.tasks(created_at DESC);
"""

_CONN = None
_CONN_PATH = None

def _db_path(transport):
    if isinstance(transport, dict):
        for k in ('db_path', 'database_path', 'sqlite_path', 'db_file'):
            v = transport.get(k)
            if v:
                return v
    DB_FILE = os.environ.get('DB_FILE', '/tmp/agent-ops/agent_ops.db')
    if DB_FILE:
        return DB_FILE
    for env in ('TASKS_DB_PATH', 'TITANKRON_DB_PATH', 'DB_PATH', 'DATABASE_PATH', 'SQLITE_PATH', 'TITANKRON_DB'):
        v = os.environ.get(env)
        if v:
            return v
    for env in ('DATABASE_URL', 'DB_URL'):
        v = os.environ.get(env)
        if v:
            if v.startswith('sqlite:///'):
                return v[len('sqlite:///'):]
            if v.startswith('sqlite://'):
                return v[len('sqlite://'):]
            return v
    return os.environ.get('DB_FILE', '/tmp/agent-ops/agent_ops.db')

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
    path = _db_path(transport)
    DB_FILE = path
    if _CONN is not None and _CONN_PATH == path:
        _CONN.executescript(_SCHEMA)
        _CONN.commit()
        return _CONN
    os.makedirs(os.path.dirname(DB_FILE) or '.', exist_ok=True)
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    conn.commit()
    _CONN = conn
    _CONN_PATH = path
    return conn

def _row_to_dict(row):
    if row is None:
        return None
    return {
        'id': row['id'],
        'title': row['title'],
        'description': row['description'],
        'status': row['status'],
        'priority': row['priority'],
        'tags': row['tags'],
        'due_at': row['due_at'],
        'created_at': row['created_at'],
        'updated_at': row['updated_at'],
    }

def _fetch_task(conn, task_id):
    cur = conn.execute('SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM main.tasks WHERE id = ?', (task_id,))
    row = cur.fetchone()
    return _row_to_dict(row) if row else None

def handle(inputs, transport=None):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    action = inputs.get('action')
    if not action and isinstance(transport, dict):
        action = transport.get('action')
    conn = _get_conn(transport)

    if action == 'create_task':
        title = inputs.get('title')
        description = inputs.get('description', '')
        if description is None or description == '':
            description = ''
        status = inputs.get('status', 'backlog')
        if status is None or status == '':
            status = 'backlog'
        priority = inputs.get('priority', 'medium')
        if priority is None or priority == '':
            priority = 'medium'
        tags_json = inputs.get('tags_json', '[]')
        if tags_json is None or tags_json == '':
            tags_json = '[]'
        due_at = inputs.get('due_at', None)
        if due_at == '':
            due_at = None
        created_at = inputs.get('created_at')
        updated_at = inputs.get('updated_at')
        if updated_at is None or updated_at == '':
            updated_at = created_at
        with conn:
            cur = conn.execute('INSERT INTO main.tasks (title, description, status, priority, tags, due_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', (title, description, status, priority, tags_json, due_at, created_at, updated_at))
            new_id = cur.lastrowid
        return _fetch_task(conn, new_id) or {}

    if action == 'get_task':
        return _fetch_task(conn, inputs.get('id')) or {}

    if action == 'update_task':
        task_id = inputs.get('id')
        existing = _fetch_task(conn, task_id)
        if existing is None:
            return {}
        field_map = [
            ('title', 'title'),
            ('description', 'description'),
            ('status', 'status'),
            ('priority', 'priority'),
            ('tags_json', 'tags'),
            ('due_at', 'due_at'),
        ]
        set_clauses = []
        params = []
        for input_key, column in field_map:
            if input_key in inputs:
                set_clauses.append(column + ' = ?')
                params.append(inputs.get(input_key))
        updated_at = inputs.get('updated_at')
        if isinstance(updated_at, str) and updated_at != '':
            set_clauses.append('updated_at = ?')
            params.append(updated_at)
        if not set_clauses:
            return existing or {}
        params.append(task_id)
        sql = 'UPDATE main.tasks SET ' + ', '.join(set_clauses) + ' WHERE id = ?'
        with conn:
            conn.execute(sql, tuple(params))
        return _fetch_task(conn, task_id) or {}

    if action == 'delete_task':
        with conn:
            cur = conn.execute('DELETE FROM main.tasks WHERE id = ?', (inputs.get('id'),))
            deleted = cur.rowcount > 0
        return {'deleted': bool(deleted)}

    if action == 'count_tasks':
        cur = conn.execute('SELECT COUNT(*) AS c FROM main.tasks')
        row = cur.fetchone()
        return {'count': int(row['c'])}

    if action == 'count_by_status':
        cur = conn.execute('SELECT status, COUNT(*) AS c FROM main.tasks GROUP BY status')
        counts = {}
        for r in cur.fetchall():
            counts[r['status']] = int(r['c'])
        return {'counts': counts}

    if action == 'list_tasks':
        q = inputs.get('q')
        status = inputs.get('status')
        priority = inputs.get('priority')
        tag_json_substr = inputs.get('tag_json_substr')
        due_state = inputs.get('due_state')
        sort = inputs.get('sort') or 'updated_desc'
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
        where_clauses = []
        params = []
        if q is not None:
            where_clauses.append("(LOWER(title) LIKE '%'||LOWER(?)||'%' OR LOWER(description) LIKE '%'||LOWER(?)||'%' OR LOWER(tags) LIKE '%'||LOWER(?)||'%')")
            params.extend([q, q, q])
        if status is not None:
            where_clauses.append('status = ?')
            params.append(status)
        if priority is not None:
            where_clauses.append('priority = ?')
            params.append(priority)
        if due_state == 'overdue':
            where_clauses.append("due_at IS NOT NULL AND due_at < datetime('now') AND status NOT IN ('done','cancelled')")
        elif due_state == 'today':
            where_clauses.append("due_at IS NOT NULL AND date(due_at) = date('now')")
        elif due_state == 'upcoming':
            where_clauses.append("due_at IS NOT NULL AND date(due_at) > date('now')")
        elif due_state == 'none':
            where_clauses.append('due_at IS NULL')
        sort_map = {
            'updated_desc': 'updated_at DESC, id DESC',
            'created_desc': 'created_at DESC, id DESC',
            'due_at_asc': '(due_at IS NULL) ASC, due_at ASC, id ASC',
            'priority': "CASE priority WHEN 'urgent' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 ELSE 4 END ASC, updated_at DESC, id DESC",
        }
        order_by = sort_map.get(sort, sort_map['updated_desc'])
        where_sql = (' WHERE ' + ' AND '.join(where_clauses)) if where_clauses else ''
        if tag_json_substr is not None:
            sql = 'SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM main.tasks' + where_sql + ' ORDER BY ' + order_by
            cur = conn.execute(sql, tuple(params))
            rows = [_row_to_dict(r) for r in cur.fetchall()]
            filtered = []
            for r in rows:
                try:
                    parsed = json.loads(r['tags']) if r['tags'] is not None else []
                except Exception:
                    parsed = []
                if isinstance(parsed, list) and tag_json_substr in parsed:
                    filtered.append(r)
            total = len(filtered)
            pages = int(math.ceil(total / page_size)) if total > 0 else 0
            start = (page - 1) * page_size
            items = filtered[start:start + page_size]
            return {'items': items, 'total': int(total), 'page': int(page), 'page_size': int(page_size), 'pages': int(pages)}
        else:
            count_sql = 'SELECT COUNT(*) AS c FROM main.tasks' + where_sql
            cur = conn.execute(count_sql, tuple(params))
            total = int(cur.fetchone()['c'])
            pages = int(math.ceil(total / page_size)) if total > 0 else 0
            offset = (page - 1) * page_size
            sql = 'SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM main.tasks' + where_sql + ' ORDER BY ' + order_by + ' LIMIT ? OFFSET ?'
            cur = conn.execute(sql, tuple(params + [page_size, offset]))
            items = [_row_to_dict(r) for r in cur.fetchall()]
            return {'items': items, 'total': int(total), 'page': int(page), 'page_size': int(page_size), 'pages': int(pages)}

    if action == 'search_tasks':
        q = inputs.get('q')
        try:
            limit = int(inputs.get('limit', 50))
        except Exception:
            limit = 50
        cur = conn.execute("SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM main.tasks WHERE (LOWER(title) LIKE '%'||LOWER(?)||'%' OR LOWER(description) LIKE '%'||LOWER(?)||'%' OR LOWER(tags) LIKE '%'||LOWER(?)||'%') ORDER BY updated_at DESC, id DESC LIMIT ?", (q, q, q, limit))
        items = [_row_to_dict(r) for r in cur.fetchall()]
        return {'items': items}

    if action == 'list_all':
        cur = conn.execute('SELECT id, title, description, status, priority, tags, due_at, created_at, updated_at FROM main.tasks ORDER BY id ASC')
        items = [_row_to_dict(r) for r in cur.fetchall()]
        return {'items': items}

    if action == 'clear_all':
        with conn:
            cur = conn.execute('DELETE FROM main.tasks')
            cleared = cur.rowcount
        return {'cleared': int(cleared) if cleared is not None and cleared >= 0 else 0}

    if action == 'insert_with_id':
        task_id = inputs.get('id')
        title = inputs.get('title')
        description = inputs.get('description', '')
        if description is None or description == '':
            description = ''
        status = inputs.get('status', 'backlog')
        if status is None or status == '':
            status = 'backlog'
        priority = inputs.get('priority', 'medium')
        if priority is None or priority == '':
            priority = 'medium'
        tags_json = inputs.get('tags_json', '[]')
        if tags_json is None or tags_json == '':
            tags_json = '[]'
        due_at = inputs.get('due_at', None)
        if due_at == '':
            due_at = None
        created_at = inputs.get('created_at')
        updated_at = inputs.get('updated_at')
        if updated_at is None or updated_at == '':
            updated_at = created_at
        with conn:
            conn.execute('INSERT INTO main.tasks (id, title, description, status, priority, tags, due_at, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)', (task_id, title, description, status, priority, tags_json, due_at, created_at, updated_at))
        return _fetch_task(conn, task_id) or {}

    if action == 'metrics_for_dashboard':
        now_iso = inputs.get('now_iso')
        start_of_day_iso = inputs.get('start_of_day_iso')
        cur = conn.execute("SELECT COUNT(*) AS c FROM main.tasks WHERE status NOT IN ('done','cancelled')")
        open_tasks = int(cur.fetchone()['c'])
        cur = conn.execute('SELECT COUNT(*) AS c FROM main.tasks WHERE status = ?', ('in_progress',))
        in_progress = int(cur.fetchone()['c'])
        cur = conn.execute('SELECT COUNT(*) AS c FROM main.tasks WHERE status = ?', ('blocked',))
        blocked = int(cur.fetchone()['c'])
        cur = conn.execute('SELECT COUNT(*) AS c FROM main.tasks WHERE status = ? AND updated_at >= ? AND updated_at <= ?', ('done', start_of_day_iso, now_iso))
        completed_today = int(cur.fetchone()['c'])
        cur = conn.execute('SELECT status, COUNT(*) AS c FROM main.tasks GROUP BY status')
        counts = {}
        for r in cur.fetchall():
            counts[r['status']] = int(r['c'])
        return {'open_tasks': int(open_tasks), 'in_progress': int(in_progress), 'blocked': int(blocked), 'completed_today': int(completed_today), 'counts': counts}

    return {'error': 'unknown_action'}
