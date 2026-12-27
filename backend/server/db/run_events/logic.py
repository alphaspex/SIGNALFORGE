import os
import sqlite3
import math

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['dashboard_ops', 'task_detail_ops', 'run_event_list_ops', 'run_event_create_ops', 'search_ops', 'export_ops', 'import_ops', 'reset_ops']
RULES = ['fk_cascade_from_tasks', 'ops_enforces_limits']
DATA = []

_VALID_TYPES = ('message', 'decision', 'tool_result', 'error', 'status_change')
_VALID_SEVERITIES = ('info', 'warning', 'error')


def _resolve_db_path(transport):
    if isinstance(transport, dict):
        for key in ('db_path', 'database_path', 'sqlite_path', 'path'):
            val = transport.get(key)
            if isinstance(val, str) and val:
                return val
    for key in ('DATABASE_PATH', 'DB_PATH', 'SQLITE_PATH', 'SQLITE_DB_PATH', 'TITANKRON_DATABASE_PATH', 'TITANKRON_DB_PATH', 'DATABASE_URL'):
        val = os.environ.get(key)
        if val:
            if val.startswith('sqlite:///'):
                return val[len('sqlite:///'):]
            if val.startswith('sqlite://'):
                return val[len('sqlite://'):]
            return val
    return os.path.join(os.getcwd(), 'server', 'db', 'app.db')


def _get_connection(transport):
    if isinstance(transport, dict):
        for key in ('connection', 'conn', 'db_connection', 'sqlite_connection'):
            conn = transport.get(key)
            if isinstance(conn, sqlite3.Connection):
                return conn, False
        getter = transport.get('get_connection')
        if callable(getter):
            conn = getter()
            if isinstance(conn, sqlite3.Connection):
                return conn, False
    path = _resolve_db_path(transport)
    if path != ':memory:':
        directory = os.path.dirname(os.path.abspath(path))
        if directory:
            os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn, True


def _init_schema(conn):
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute("CREATE TABLE IF NOT EXISTS run_events (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE, type TEXT NOT NULL CHECK (type IN ('message','decision','tool_result','error','status_change')), content TEXT NOT NULL, severity TEXT NOT NULL DEFAULT 'info' CHECK (severity IN ('info','warning','error')), created_at TEXT NOT NULL)")
    conn.execute('CREATE INDEX IF NOT EXISTS idx_run_events_task_id ON run_events(task_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_run_events_created_at ON run_events(created_at DESC)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_run_events_type ON run_events(type)')
    conn.commit()


def _error(message):
    return {'error': str(message)}


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _row_to_event(row, with_title=False):
    event = {
        'id': row['id'],
        'task_id': row['task_id'],
        'type': row['type'],
        'content': row['content'],
        'severity': row['severity'],
        'created_at': row['created_at'],
    }
    if with_title:
        try:
            event['task_title'] = row['task_title']
        except Exception:
            event['task_title'] = None
    return event


def _validate_event_fields(inputs, require_id=False):
    if require_id:
        if not _is_int(inputs.get('id')):
            return _error('id is required and must be int'), None
    if not _is_int(inputs.get('task_id')):
        return _error('task_id is required and must be int'), None
    if inputs.get('type') not in _VALID_TYPES:
        return _error('type is required and must be one of message|decision|tool_result|error|status_change'), None
    content = inputs.get('content')
    if not isinstance(content, str) or not content:
        return _error('content is required and must be non-empty string'), None
    severity = inputs.get('severity')
    if severity is None:
        severity = 'info'
    if severity not in _VALID_SEVERITIES:
        return _error('severity must be one of info|warning|error'), None
    created_at = inputs.get('created_at')
    if not isinstance(created_at, str) or not created_at:
        return _error('created_at is required and must be non-empty string'), None
    return None, severity


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if transport is None:
        transport = {}
    if not isinstance(inputs, dict):
        return _error('inputs must be a dict')
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if not action:
        return _error('action is required')
    conn = None
    should_close = False
    try:
        conn, should_close = _get_connection(transport)
        if conn.row_factory is None:
            conn.row_factory = sqlite3.Row
        _init_schema(conn)
        conn.execute('PRAGMA foreign_keys=ON')
        if action == 'create_run_event':
            err, severity = _validate_event_fields(inputs, require_id=False)
            if err:
                return err
            try:
                with conn:
                    cur = conn.execute('INSERT INTO run_events (task_id, type, content, severity, created_at) VALUES (?, ?, ?, ?, ?)', (inputs['task_id'], inputs['type'], inputs['content'], severity, inputs['created_at']))
                    new_id = cur.lastrowid
            except sqlite3.Error as exc:
                return _error(str(exc))
            row = conn.execute('SELECT id, task_id, type, content, severity, created_at FROM run_events WHERE id = ?', (new_id,)).fetchone()
            return {'run_event': _row_to_event(row) if row else None}
        elif action == 'get_run_event':
            if not _is_int(inputs.get('id')):
                return _error('id is required and must be int')
            row = conn.execute('SELECT id, task_id, type, content, severity, created_at FROM run_events WHERE id = ?', (inputs['id'],)).fetchone()
            return {'run_event': _row_to_event(row) if row else None}
        elif action == 'list_run_events':
            page = inputs.get('page')
            if not _is_int(page) or page < 1:
                return _error('page is required and must be int >= 1')
            page_size = inputs.get('page_size')
            if page_size is None:
                page_size = 50
            if not _is_int(page_size) or page_size < 1:
                return _error('page_size must be int >= 1')
            conditions = []
            params = []
            if inputs.get('task_id') is not None:
                if not _is_int(inputs.get('task_id')):
                    return _error('task_id must be int')
                conditions.append('run_events.task_id = ?')
                params.append(inputs['task_id'])
            if inputs.get('type') is not None:
                if inputs['type'] not in _VALID_TYPES:
                    return _error('type must be one of message|decision|tool_result|error|status_change')
                conditions.append('run_events.type = ?')
                params.append(inputs['type'])
            if inputs.get('severity') is not None:
                if inputs['severity'] not in _VALID_SEVERITIES:
                    return _error('severity must be one of info|warning|error')
                conditions.append('run_events.severity = ?')
                params.append(inputs['severity'])
            if inputs.get('date_from') is not None:
                if not isinstance(inputs['date_from'], str) or not inputs['date_from']:
                    return _error('date_from must be non-empty string')
                conditions.append('run_events.created_at >= ?')
                params.append(inputs['date_from'])
            if inputs.get('date_to') is not None:
                if not isinstance(inputs['date_to'], str) or not inputs['date_to']:
                    return _error('date_to must be non-empty string')
                conditions.append('run_events.created_at <= ?')
                params.append(inputs['date_to'])
            where_clause = (' WHERE ' + ' AND '.join(conditions)) if conditions else ''
            total_row = conn.execute('SELECT COUNT(*) AS c FROM run_events' + where_clause, tuple(params)).fetchone()
            total = total_row['c'] if total_row else 0
            pages = int(math.ceil(total / page_size)) if total > 0 else 0
            offset = (page - 1) * page_size
            query = ('SELECT run_events.id, run_events.task_id, run_events.type, run_events.content, run_events.severity, run_events.created_at, tasks.title AS task_title FROM run_events LEFT JOIN tasks ON tasks.id = run_events.task_id' + where_clause + ' ORDER BY run_events.created_at DESC, run_events.id DESC LIMIT ? OFFSET ?')
            rows = conn.execute(query, tuple(params) + (page_size, offset)).fetchall()
            items = [_row_to_event(r, with_title=True) for r in rows]
            return {'items': items, 'total': total, 'page': page, 'page_size': page_size, 'pages': pages}
        elif action == 'list_recent':
            limit = inputs.get('limit')
            if not _is_int(limit) or limit < 1:
                return _error('limit is required and must be int >= 1')
            rows = conn.execute('SELECT run_events.id, run_events.task_id, run_events.type, run_events.content, run_events.severity, run_events.created_at, tasks.title AS task_title FROM run_events LEFT JOIN tasks ON tasks.id = run_events.task_id ORDER BY run_events.created_at DESC, run_events.id DESC LIMIT ?', (limit,)).fetchall()
            return {'items': [_row_to_event(r, with_title=True) for r in rows]}
        elif action == 'count_run_events':
            row = conn.execute('SELECT COUNT(*) AS c FROM run_events').fetchone()
            return {'count': row['c'] if row else 0}
        elif action == 'count_since':
            since_iso = inputs.get('since_iso')
            if not isinstance(since_iso, str) or not since_iso:
                return _error('since_iso is required and must be non-empty string')
            row = conn.execute('SELECT COUNT(*) AS c FROM run_events WHERE created_at >= ?', (since_iso,)).fetchone()
            return {'count': row['c'] if row else 0}
        elif action == 'search_run_events':
            q = inputs.get('q')
            if not isinstance(q, str):
                return _error('q is required and must be string')
            limit = inputs.get('limit')
            if limit is None:
                limit = 50
            if not _is_int(limit) or limit < 1:
                return _error('limit must be int >= 1')
            rows = conn.execute("SELECT id, task_id, type, content, severity, created_at FROM run_events WHERE content LIKE '%'||?||'%' ORDER BY created_at DESC, id DESC LIMIT ?", (q, limit)).fetchall()
            return {'items': [_row_to_event(r) for r in rows]}
        elif action == 'list_all':
            rows = conn.execute('SELECT id, task_id, type, content, severity, created_at FROM run_events ORDER BY id ASC').fetchall()
            return {'items': [_row_to_event(r) for r in rows]}
        elif action == 'clear_all':
            try:
                with conn:
                    cur = conn.execute('DELETE FROM run_events')
                    cleared = cur.rowcount
            except sqlite3.Error as exc:
                return _error(str(exc))
            if cleared is None or cleared < 0:
                cleared = 0
            return {'cleared': cleared}
        elif action == 'insert_with_id':
            err, severity = _validate_event_fields(inputs, require_id=True)
            if err:
                return err
            try:
                with conn:
                    conn.execute('INSERT INTO run_events (id, task_id, type, content, severity, created_at) VALUES (?, ?, ?, ?, ?, ?)', (inputs['id'], inputs['task_id'], inputs['type'], inputs['content'], severity, inputs['created_at']))
            except sqlite3.Error as exc:
                return _error(str(exc))
            row = conn.execute('SELECT id, task_id, type, content, severity, created_at FROM run_events WHERE id = ?', (inputs['id'],)).fetchone()
            return {'run_event': _row_to_event(row) if row else None}
        else:
            return _error('unknown action: ' + str(action))
    except sqlite3.Error as exc:
        return _error(str(exc))
    except Exception as exc:
        return _error(str(exc))
    finally:
        if conn is not None and should_close:
            try:
                conn.close()
            except Exception:
                pass
