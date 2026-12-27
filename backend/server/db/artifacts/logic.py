import os
import sqlite3
import threading
import math

TABLE = 'artifacts'
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['task_detail_ops', 'artifact_list_ops', 'artifact_create_ops', 'artifact_detail_ops', 'search_ops', 'export_ops', 'import_ops', 'reset_ops', 'dashboard_ops']
RULES = ['never_execute_content', 'ops_enforces_1mb_limit']

_BS = chr(92)
_LOCK = threading.Lock()
_OWNED_CONN = None
_INITIALIZED = set()

_FULL_COLUMNS = ['id', 'task_id', 'name', 'media_type', 'size_bytes', 'text_content', 'created_at']
_LIGHT_COLUMNS = ['id', 'task_id', 'name', 'media_type', 'size_bytes', 'created_at']

def _env_db_path():
    for key in ('ARTIFACTS_DB_PATH', 'DATABASE_PATH', 'DB_PATH', 'SQLITE_PATH', 'TITANKRON_DB_PATH', 'ARTIFACTS_DB'):
        v = os.environ.get(key)
        if v:
            return v
    url = os.environ.get('DATABASE_URL') or os.environ.get('DB_URL') or ''
    if url:
        if url.startswith('sqlite:///'):
            return url[len('sqlite:///'):]
        if url.startswith('sqlite://'):
            return url[len('sqlite://'):]
        if url.startswith('sqlite:'):
            return url[len('sqlite:'):]
        return url
    return 'artifacts.db'

def _init_schema(conn):
    try:
        conn.execute('PRAGMA foreign_keys=ON')
    except Exception:
        pass
    conn.execute("CREATE TABLE IF NOT EXISTS artifacts (id INTEGER PRIMARY KEY AUTOINCREMENT, task_id INTEGER NULL REFERENCES tasks(id) ON DELETE SET NULL, name TEXT NOT NULL, media_type TEXT NOT NULL DEFAULT 'text/plain', size_bytes INTEGER NOT NULL DEFAULT 0, text_content TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL)")
    conn.execute('CREATE INDEX IF NOT EXISTS idx_artifacts_task_id ON artifacts(task_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_artifacts_created_at ON artifacts(created_at DESC)')
    try:
        conn.commit()
    except Exception:
        pass

def _get_connection(transport):
    global _OWNED_CONN
    if isinstance(transport, dict):
        for key in ('connection', 'conn', 'db', 'db_connection', 'sqlite_connection'):
            v = transport.get(key)
            if v is not None and hasattr(v, 'execute'):
                cid = id(v)
                if cid not in _INITIALIZED:
                    with _LOCK:
                        if cid not in _INITIALIZED:
                            _init_schema(v)
                            _INITIALIZED.add(cid)
                return v
        for key in ('get_connection', 'connection_factory', 'get_conn'):
            v = transport.get(key)
            if callable(v):
                conn = v()
                if conn is not None and hasattr(conn, 'execute'):
                    cid = id(conn)
                    if cid not in _INITIALIZED:
                        with _LOCK:
                            if cid not in _INITIALIZED:
                                _init_schema(conn)
                                _INITIALIZED.add(cid)
                    return conn
    with _LOCK:
        if _OWNED_CONN is None:
            path = _env_db_path()
            _OWNED_CONN = sqlite3.connect(path, check_same_thread=False)
            _init_schema(_OWNED_CONN)
            _INITIALIZED.add(id(_OWNED_CONN))
        else:
            if id(_OWNED_CONN) not in _INITIALIZED:
                _init_schema(_OWNED_CONN)
                _INITIALIZED.add(id(_OWNED_CONN))
        return _OWNED_CONN

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)

def _require_int(inputs, key):
    if key not in inputs or inputs.get(key) is None:
        raise ValueError(key + ' is required')
    v = inputs.get(key)
    if not _is_int(v):
        raise ValueError(key + ' must be int')
    return v

def _optional_int(inputs, key, default=None):
    if key not in inputs or inputs.get(key) is None:
        return default
    v = inputs.get(key)
    if not _is_int(v):
        raise ValueError(key + ' must be int')
    return v

def _validate_task_id(inputs):
    if 'task_id' not in inputs or inputs.get('task_id') is None:
        return None
    v = inputs.get('task_id')
    if not _is_int(v):
        raise ValueError('task_id must be int or null')
    return v

def _require_name(inputs):
    if 'name' not in inputs or inputs.get('name') is None:
        raise ValueError('name is required')
    v = inputs.get('name')
    if not isinstance(v, str):
        raise ValueError('name must be string')
    if not v.strip():
        raise ValueError('name must be non-empty')
    return v

def _require_created_at(inputs):
    if 'created_at' not in inputs or inputs.get('created_at') is None:
        raise ValueError('created_at is required')
    v = inputs.get('created_at')
    if not isinstance(v, str):
        raise ValueError('created_at must be string')
    if not v.strip():
        raise ValueError('created_at must be non-empty')
    return v

def _optional_media_type(inputs):
    if 'media_type' not in inputs or inputs.get('media_type') is None:
        return 'text/plain'
    v = inputs.get('media_type')
    if not isinstance(v, str):
        raise ValueError('media_type must be string')
    return v

def _optional_size_bytes(inputs):
    if 'size_bytes' not in inputs or inputs.get('size_bytes') is None:
        return 0
    v = inputs.get('size_bytes')
    if not _is_int(v):
        raise ValueError('size_bytes must be int')
    if v < 0:
        raise ValueError('size_bytes must be >= 0')
    return v

def _optional_text_content(inputs):
    if 'text_content' not in inputs or inputs.get('text_content') is None:
        return ''
    v = inputs.get('text_content')
    if not isinstance(v, str):
        raise ValueError('text_content must be string')
    return v

def _escape_like(q):
    return q.replace(_BS, _BS + _BS).replace('%', _BS + '%').replace('_', _BS + '_')

def _row_to_dict(cur, row):
    if row is None:
        return None
    if isinstance(row, dict):
        return dict(row)
    cols = [d[0] for d in cur.description] if cur.description else []
    return dict(zip(cols, row))

def _fetch_one(conn, sql, params):
    cur = conn.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        return None
    return _row_to_dict(cur, row)

def _fetch_all(conn, sql, params):
    cur = conn.execute(sql, params)
    rows = cur.fetchall()
    return [_row_to_dict(cur, r) for r in rows]

def _build_filters(inputs):
    clauses = []
    params = []
    q = inputs.get('q') if 'q' in inputs else None
    if q is not None:
        if not isinstance(q, str):
            raise ValueError('q must be string')
        if q != '':
            pattern = '%' + _escape_like(q.lower()) + '%'
            clauses.append("(LOWER(name) LIKE ? ESCAPE '" + _BS + "' OR LOWER(text_content) LIKE ? ESCAPE '" + _BS + "')")
            params.append(pattern)
            params.append(pattern)
    if 'task_id' in inputs and inputs.get('task_id') is not None:
        tid = inputs.get('task_id')
        if not _is_int(tid):
            raise ValueError('task_id must be int')
        clauses.append('task_id = ?')
        params.append(tid)
    if 'media_type' in inputs and inputs.get('media_type') is not None:
        mt = inputs.get('media_type')
        if not isinstance(mt, str):
            raise ValueError('media_type must be string')
        clauses.append('media_type = ?')
        params.append(mt)
    where = ''
    if clauses:
        where = ' WHERE ' + ' AND '.join(clauses)
    return where, params

def _create_artifact(inputs, conn):
    task_id = _validate_task_id(inputs)
    name = _require_name(inputs)
    media_type = _optional_media_type(inputs)
    size_bytes = _optional_size_bytes(inputs)
    text_content = _optional_text_content(inputs)
    created_at = _require_created_at(inputs)
    try:
        cur = conn.execute('INSERT INTO artifacts (task_id, name, media_type, size_bytes, text_content, created_at) VALUES (?, ?, ?, ?, ?, ?)', (task_id, name, media_type, size_bytes, text_content, created_at))
        new_id = cur.lastrowid
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    artifact = _fetch_one(conn, 'SELECT id, task_id, name, media_type, size_bytes, text_content, created_at FROM artifacts WHERE id = ?', (new_id,))
    return {'artifact': artifact}

def _get_artifact(inputs, conn):
    aid = _require_int(inputs, 'id')
    if aid <= 0:
        raise ValueError('id must be > 0')
    artifact = _fetch_one(conn, 'SELECT id, task_id, name, media_type, size_bytes, text_content, created_at FROM artifacts WHERE id = ?', (aid,))
    return {'artifact': artifact}

def _delete_artifact(inputs, conn):
    aid = _require_int(inputs, 'id')
    if aid <= 0:
        raise ValueError('id must be > 0')
    try:
        cur = conn.execute('DELETE FROM artifacts WHERE id = ?', (aid,))
        deleted = cur.rowcount > 0
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    return {'deleted': bool(deleted)}

def _count_artifacts(inputs, conn):
    row = _fetch_one(conn, 'SELECT COUNT(*) AS count FROM artifacts', ())
    count = 0
    if row is not None:
        count = row.get('count', 0)
    return {'count': int(count)}

def _storage_bytes(inputs, conn):
    row = _fetch_one(conn, 'SELECT COALESCE(SUM(size_bytes), 0) AS storage_bytes FROM artifacts', ())
    val = 0
    if row is not None:
        val = row.get('storage_bytes', 0)
    return {'storage_bytes': int(val)}

def _list_artifacts(inputs, conn):
    page = _optional_int(inputs, 'page', 1)
    if page is None:
        page = 1
    if page < 1:
        raise ValueError('page must be >= 1')
    page_size = _optional_int(inputs, 'page_size', 50)
    if page_size is None:
        page_size = 50
    if page_size <= 0:
        raise ValueError('page_size must be > 0')
    where, params = _build_filters(inputs)
    total_row = _fetch_one(conn, 'SELECT COUNT(*) AS count FROM artifacts' + where, tuple(params))
    total = int(total_row.get('count', 0)) if total_row else 0
    pages = int(math.ceil(total / page_size)) if total > 0 else 0
    offset = (page - 1) * page_size
    sql = 'SELECT id, task_id, name, media_type, size_bytes, created_at FROM artifacts' + where + ' ORDER BY created_at DESC, id DESC LIMIT ? OFFSET ?'
    items = _fetch_all(conn, sql, tuple(params + [page_size, offset]))
    return {'items': items, 'total': total, 'page': page, 'page_size': page_size, 'pages': pages}

def _search_artifacts(inputs, conn):
    if 'q' not in inputs or inputs.get('q') is None:
        raise ValueError('q is required')
    q = inputs.get('q')
    if not isinstance(q, str):
        raise ValueError('q must be string')
    if not q.strip():
        return {'items': []}
    limit = _optional_int(inputs, 'limit', 50)
    if limit is None:
        limit = 50
    if limit <= 0:
        raise ValueError('limit must be > 0')
    pattern = '%' + _escape_like(q.lower()) + '%'
    sql = "SELECT id, task_id, name, media_type, size_bytes, created_at FROM artifacts WHERE (LOWER(name) LIKE ? ESCAPE '" + _BS + "' OR LOWER(text_content) LIKE ? ESCAPE '" + _BS + "') ORDER BY created_at DESC, id DESC LIMIT ?"
    items = _fetch_all(conn, sql, (pattern, pattern, limit))
    return {'items': items}

def _list_all(inputs, conn):
    items = _fetch_all(conn, 'SELECT id, task_id, name, media_type, size_bytes, text_content, created_at FROM artifacts ORDER BY id ASC', ())
    return {'items': items}

def _clear_all(inputs, conn):
    try:
        cur = conn.execute('DELETE FROM artifacts')
        cleared = cur.rowcount if cur.rowcount is not None else 0
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    return {'cleared': int(cleared)}

def _insert_with_id(inputs, conn):
    aid = _require_int(inputs, 'id')
    if aid <= 0:
        raise ValueError('id must be > 0')
    task_id = _validate_task_id(inputs)
    name = _require_name(inputs)
    media_type = _optional_media_type(inputs)
    size_bytes = _optional_size_bytes(inputs)
    text_content = _optional_text_content(inputs)
    created_at = _require_created_at(inputs)
    try:
        conn.execute('INSERT INTO artifacts (id, task_id, name, media_type, size_bytes, text_content, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)', (aid, task_id, name, media_type, size_bytes, text_content, created_at))
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    artifact = _fetch_one(conn, 'SELECT id, task_id, name, media_type, size_bytes, text_content, created_at FROM artifacts WHERE id = ?', (aid,))
    return {'artifact': artifact}

ROUTES = {
    'create_artifact': _create_artifact,
    'get_artifact': _get_artifact,
    'delete_artifact': _delete_artifact,
    'count_artifacts': _count_artifacts,
    'storage_bytes': _storage_bytes,
    'list_artifacts': _list_artifacts,
    'search_artifacts': _search_artifacts,
    'list_all': _list_all,
    'clear_all': _clear_all,
    'insert_with_id': _insert_with_id,
}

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
    handler = ROUTES.get(action)
    if handler is None:
        raise ValueError('Unknown action: ' + str(action))
    conn = _get_connection(transport)
    return handler(inputs, conn)
