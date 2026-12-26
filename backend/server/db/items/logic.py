import os
import sqlite3
import uuid
from datetime import datetime, timezone
from contextlib import contextmanager

ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
OUTBOUND_BRIDGES = []

RULES = {
    'create_item': 'Validate room_id/submitter_participant_id non-empty str, title trimmed 1-120, description str <=1000 default empty, category str <=60 default empty, base_cost int (not bool) >=0, max_bid None or int (not bool) >= base_cost. Generate uuid id and UTC ISO8601 created_at, INSERT in transaction, return row.',
    'get_by_id': 'Require item_id non-empty str. Return row dict or None if not found. Invalid input raises ValueError.',
    'get_by_id_in_room': 'Require room_id and item_id non-empty str. Return row where id and room_id match, or None.',
    'list_by_room': 'Require room_id non-empty str. Return all rows for room ORDER BY created_at ASC, id ASC, or [] if none.',
    'remove_item': 'Require room_id and item_id non-empty str. Atomically UPDATE status to removed where active; return updated row. Missing raises LookupError, already removed raises RuntimeError/ValueError containing already removed.',
}

_COLUMNS = ['id', 'room_id', 'submitter_participant_id', 'title', 'description', 'category', 'base_cost', 'max_bid', 'status', 'created_at']

_SCHEMA_STATEMENTS = [
    """CREATE TABLE IF NOT EXISTS items (
 id TEXT PRIMARY KEY,
 room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
 submitter_participant_id TEXT NOT NULL REFERENCES participants(id),
 title TEXT NOT NULL,
 description TEXT NOT NULL DEFAULT '',
 category TEXT NOT NULL DEFAULT '',
 base_cost INTEGER NOT NULL CHECK(base_cost>=0),
 max_bid INTEGER NULL CHECK(max_bid IS NULL OR max_bid>=base_cost),
 status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','removed')),
 created_at TEXT NOT NULL
)""",
    "CREATE INDEX IF NOT EXISTS idx_items_room_status_created ON items(room_id,status,created_at,id)",
    "CREATE INDEX IF NOT EXISTS idx_items_room_created ON items(room_id,created_at,id)",
]


class AlreadyRemovedError(RuntimeError, ValueError):
    pass


def _transport_get(transport, key):
    if transport is None:
        return None
    if isinstance(transport, dict):
        return transport.get(key)
    return getattr(transport, key, None)


def _is_connection(obj):
    return obj is not None and (hasattr(obj, 'execute') or hasattr(obj, 'cursor'))


def _db_path():
    for key in ('DATABASE_PATH','DATABASE_URL','DB_PATH','SQLITE_PATH','SQLITE_DB_PATH','TITANKRON_DATABASE_URL'):
        val = (os.environ.get(key) or '').strip()
        for prefix in ('sqlite:///','sqlite://','sqlite:'):
            if val.startswith(prefix):
                val = val[len(prefix):].strip()
                break
        if val and val != ':memory:':
            return val
    return '/tmp/ephemeral_auction.db'


def _connect():
    conn = sqlite3.connect(_db_path(), timeout=30, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA busy_timeout=5000')
    _ensure_schema(conn)
    conn.commit()
    return conn


def _resolve_connection(transport):
    if _is_connection(transport):
        return transport, False
    for key in ('db_connection', 'connection', 'conn', 'db', 'sqlite_connection', 'database'):
        val = _transport_get(transport, key)
        if _is_connection(val):
            return val, False
        if callable(val):
            try:
                conn = val()
            except TypeError:
                continue
            if _is_connection(conn):
                return conn, False
    for key in ('get_connection', 'get_db', 'connect'):
        val = _transport_get(transport, key)
        if callable(val):
            conn = val()
            if _is_connection(conn):
                return conn, False
    cursor = _transport_get(transport, 'cursor')
    if cursor is not None and hasattr(cursor, 'connection'):
        return cursor.connection, False
    return _connect(), True


def _execute(conn, sql, params=()):
    if hasattr(conn, 'execute'):
        return conn.execute(sql, params)
    cur = conn.cursor()
    cur.execute(sql, params)
    return cur


def _commit(conn):
    if hasattr(conn, 'commit'):
        conn.commit()


def _rollback(conn):
    if hasattr(conn, 'rollback'):
        try:
            conn.rollback()
        except Exception:
            pass


def _ensure_schema(conn):
    for stmt in _SCHEMA_STATEMENTS:
        _execute(conn, stmt)
    _commit(conn)


@contextmanager
def _db(transport):
    conn, owned = _resolve_connection(transport)
    try:
        _ensure_schema(conn)
        yield conn
    finally:
        if owned:
            try:
                conn.close()
            except Exception:
                pass


def _row_to_dict(row, cursor=None):
    if row is None:
        return None
    if isinstance(row, dict):
        data = row
    else:
        keys = None
        if cursor is not None and cursor.description:
            keys = [d[0] for d in cursor.description]
        elif hasattr(row, 'keys'):
            try:
                keys = list(row.keys())
            except Exception:
                keys = None
        if keys:
            data = {k: row[i] if not isinstance(row, dict) else row.get(k) for i, k in enumerate(keys)}
        else:
            data = dict(row)
    result = {}
    for col in _COLUMNS:
        val = data.get(col)
        if col in ('base_cost', 'max_bid') and val is not None:
            val = int(val)
        result[col] = val
    return result


def _require_nonempty_str(inputs, field):
    val = inputs.get(field) if isinstance(inputs, dict) else None
    if not isinstance(val, str) or not val.strip():
        raise ValueError(f'{field} must be a non-empty string')
    return val


def _validate_int_not_bool(value, field):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'{field} must be an integer')
    return value


def _create_item(inputs, transport):
    if not isinstance(inputs, dict):
        raise ValueError('inputs must be a dict')
    room_id = _require_nonempty_str(inputs, 'room_id')
    submitter_participant_id = _require_nonempty_str(inputs, 'submitter_participant_id')
    if 'title' not in inputs:
        raise ValueError('title is required')
    title_raw = inputs.get('title')
    if not isinstance(title_raw, str):
        raise ValueError('title must be a string')
    title = title_raw.strip()
    if len(title) < 1 or len(title) > 120:
        raise ValueError('title trimmed length must be 1-120')
    if 'description' in inputs and inputs.get('description') is not None:
        description = inputs.get('description')
        if not isinstance(description, str):
            raise ValueError('description must be a string')
        if len(description) > 1000:
            raise ValueError('description must be <=1000 chars')
    elif 'description' in inputs and inputs.get('description') is None:
        raise ValueError('description must be a string')
    else:
        description = ''
    if 'category' in inputs and inputs.get('category') is not None:
        category = inputs.get('category')
        if not isinstance(category, str):
            raise ValueError('category must be a string')
        if len(category) > 60:
            raise ValueError('category must be <=60 chars')
    elif 'category' in inputs and inputs.get('category') is None:
        raise ValueError('category must be a string')
    else:
        category = ''
    if 'base_cost' not in inputs:
        raise ValueError('base_cost is required')
    base_cost = _validate_int_not_bool(inputs.get('base_cost'), 'base_cost')
    if base_cost < 0:
        raise ValueError('base_cost must be >=0')
    max_bid = inputs.get('max_bid', None) if 'max_bid' in inputs else None
    if max_bid is not None:
        max_bid = _validate_int_not_bool(max_bid, 'max_bid')
        if max_bid < base_cost:
            raise ValueError('max_bid must be >= base_cost')
    item_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    with _db(transport) as conn:
        try:
            _execute(conn, 'INSERT INTO items (id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', (item_id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, 'active', created_at))
            _commit(conn)
        except Exception:
            _rollback(conn)
            raise
        cur = _execute(conn, 'SELECT id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at FROM items WHERE id = ?', (item_id,))
        row = cur.fetchone()
        return _row_to_dict(row, cur)


def _get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        raise ValueError('inputs must be a dict')
    item_id = _require_nonempty_str(inputs, 'item_id')
    with _db(transport) as conn:
        cur = _execute(conn, 'SELECT id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at FROM items WHERE id = ?', (item_id,))
        row = cur.fetchone()
        return _row_to_dict(row, cur) if row is not None else None


def _get_by_id_in_room(inputs, transport):
    if not isinstance(inputs, dict):
        raise ValueError('inputs must be a dict')
    room_id = _require_nonempty_str(inputs, 'room_id')
    item_id = _require_nonempty_str(inputs, 'item_id')
    with _db(transport) as conn:
        cur = _execute(conn, 'SELECT id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at FROM items WHERE id = ? AND room_id = ?', (item_id, room_id))
        row = cur.fetchone()
        return _row_to_dict(row, cur) if row is not None else None


def _list_by_room(inputs, transport):
    if not isinstance(inputs, dict):
        raise ValueError('inputs must be a dict')
    room_id = _require_nonempty_str(inputs, 'room_id')
    with _db(transport) as conn:
        cur = _execute(conn, 'SELECT id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at FROM items WHERE room_id = ? ORDER BY created_at ASC, id ASC', (room_id,))
        rows = cur.fetchall()
        return [_row_to_dict(r, cur) for r in rows]


def _remove_item(inputs, transport):
    if not isinstance(inputs, dict):
        raise ValueError('inputs must be a dict')
    room_id = _require_nonempty_str(inputs, 'room_id')
    item_id = _require_nonempty_str(inputs, 'item_id')
    with _db(transport) as conn:
        try:
            cur = _execute(conn, "UPDATE items SET status = 'removed' WHERE id = ? AND room_id = ? AND status = 'active'", (item_id, room_id))
            updated = cur.rowcount if cur.rowcount is not None else 0
            _commit(conn)
        except Exception:
            _rollback(conn)
            raise
        if updated:
            cur2 = _execute(conn, 'SELECT id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at FROM items WHERE id = ? AND room_id = ?', (item_id, room_id))
            row = cur2.fetchone()
            return _row_to_dict(row, cur2)
        cur3 = _execute(conn, 'SELECT id, room_id, submitter_participant_id, title, description, category, base_cost, max_bid, status, created_at FROM items WHERE id = ? AND room_id = ?', (item_id, room_id))
        existing = cur3.fetchone()
        if existing is None:
            raise LookupError('item not found')
        existing_dict = _row_to_dict(existing, cur3)
        if existing_dict.get('status') == 'removed':
            raise AlreadyRemovedError('already removed: item already removed')
        raise AlreadyRemovedError('already removed: item already removed')


ROUTES = {
    'create_item': _create_item,
    'get_by_id': _get_by_id,
    'get_by_id_in_room': _get_by_id_in_room,
    'list_by_room': _list_by_room,
    'remove_item': _remove_item,
}


def handle(inputs, transport):
    if inputs is None:
        inputs = {}
    if not isinstance(inputs, dict):
        raise ValueError('inputs must be a dict')
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    elif transport is not None:
        action = getattr(transport, 'action', None)
    if not action:
        action = inputs.get('action')
    handler = ROUTES.get(action)
    if handler is None:
        raise ValueError(f'unknown action: {action}')
    return handler(inputs, transport)
