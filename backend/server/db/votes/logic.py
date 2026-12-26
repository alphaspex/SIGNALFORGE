import os
import sqlite3
import uuid
from datetime import datetime, timezone

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
RULES = []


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


def _connect(transport=None):
    conn = sqlite3.connect(_db_path(), timeout=30, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA busy_timeout=5000')
    _init_schema(conn)
    conn.commit()
    return conn


def _init_schema(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS votes (id TEXT PRIMARY KEY, room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, item_id TEXT NOT NULL REFERENCES items(id) ON DELETE CASCADE, voter_participant_id TEXT NOT NULL REFERENCES participants(id), weight INTEGER NOT NULL DEFAULT 1 CHECK(weight=1), created_at TEXT NOT NULL, UNIQUE(item_id, voter_participant_id))")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_votes_room_item ON votes(room_id, item_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_votes_item ON votes(item_id)")


def _err(message, status):
    return {'ok': False, 'error': message, 'status': status}


def _valid_str(value):
    return isinstance(value, str) and value.strip() != ''


def _row_dict(row):
    return {
        'id': row['id'],
        'room_id': row['room_id'],
        'item_id': row['item_id'],
        'voter_participant_id': row['voter_participant_id'],
        'weight': row['weight'],
        'created_at': row['created_at'],
    }


def _cast_vote(inputs, transport):
    room_id = inputs.get('room_id')
    item_id = inputs.get('item_id')
    voter_participant_id = inputs.get('voter_participant_id')
    if not _valid_str(room_id) or not _valid_str(item_id) or not _valid_str(voter_participant_id):
        return _err('missing or invalid required inputs', 400)
    conn = None
    try:
        conn = _connect(transport)
        _init_schema(conn)
        conn.execute('BEGIN IMMEDIATE')
        try:
            room_row = conn.execute('SELECT phase, voting_locked FROM rooms WHERE id = ?', (room_id,)).fetchone()
            if room_row is None:
                conn.execute('ROLLBACK')
                return _err('room not found', 404)
            if room_row['phase'] != 'voting' or room_row['voting_locked'] != 0:
                conn.execute('ROLLBACK')
                return _err('voting not open', 409)
            item_row = conn.execute('SELECT room_id, status FROM items WHERE id = ?', (item_id,)).fetchone()
            if item_row is None or item_row['room_id'] != room_id:
                conn.execute('ROLLBACK')
                return _err('item not found', 404)
            if item_row['status'] != 'active':
                conn.execute('ROLLBACK')
                return _err('item not active', 409)
            vote_id = str(uuid.uuid4())
            created_at = datetime.now(timezone.utc).isoformat()
            try:
                conn.execute('INSERT INTO votes (id, room_id, item_id, voter_participant_id, weight, created_at) VALUES (?, ?, ?, ?, 1, ?)', (vote_id, room_id, item_id, voter_participant_id, created_at))
            except sqlite3.IntegrityError as exc:
                conn.execute('ROLLBACK')
                return _err(str(exc) or 'integrity error', 409)
            row = conn.execute('SELECT id, room_id, item_id, voter_participant_id, weight, created_at FROM votes WHERE id = ?', (vote_id,)).fetchone()
            conn.execute('COMMIT')
            return {'ok': True, 'data': _row_dict(row)}
        except sqlite3.IntegrityError as exc:
            try:
                conn.execute('ROLLBACK')
            except Exception:
                pass
            return _err(str(exc) or 'integrity error', 409)
        except Exception as exc:
            try:
                conn.execute('ROLLBACK')
            except Exception:
                pass
            # If already returned above, this is unexpected
            return _err(str(exc) or 'database error', 500)
    except sqlite3.IntegrityError as exc:
        return _err(str(exc) or 'integrity error', 409)
    except Exception as exc:
        return _err(str(exc) or 'database error', 500)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _list_by_room(inputs, transport):
    room_id = inputs.get('room_id')
    if not _valid_str(room_id):
        return _err('missing or invalid required inputs', 400)
    conn = None
    try:
        conn = _connect(transport)
        _init_schema(conn)
        rows = conn.execute('SELECT id, room_id, item_id, voter_participant_id, weight, created_at FROM votes WHERE room_id = ? ORDER BY created_at ASC, id ASC', (room_id,)).fetchall()
        return {'ok': True, 'data': [_row_dict(r) for r in rows]}
    except Exception as exc:
        return _err(str(exc) or 'database error', 500)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _count_by_item(inputs, transport):
    item_id = inputs.get('item_id')
    if not _valid_str(item_id):
        return _err('missing or invalid required inputs', 400)
    conn = None
    try:
        conn = _connect(transport)
        _init_schema(conn)
        row = conn.execute('SELECT COUNT(*) AS c FROM votes WHERE item_id = ?', (item_id,)).fetchone()
        count = int(row['c']) if row is not None else 0
        return {'ok': True, 'data': count}
    except Exception as exc:
        return _err(str(exc) or 'database error', 500)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def _counts_by_room(inputs, transport):
    room_id = inputs.get('room_id')
    if not _valid_str(room_id):
        return _err('missing or invalid required inputs', 400)
    conn = None
    try:
        conn = _connect(transport)
        _init_schema(conn)
        rows = conn.execute('SELECT item_id, COUNT(*) AS c FROM votes WHERE room_id = ? GROUP BY item_id', (room_id,)).fetchall()
        data = {}
        for r in rows:
            data[r['item_id']] = int(r['c'])
        return {'ok': True, 'data': data}
    except Exception as exc:
        return _err(str(exc) or 'database error', 500)
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = inputs.get('action') or transport.get('action')
    if action == 'cast_vote':
        return _cast_vote(inputs, transport)
    elif action == 'list_by_room':
        return _list_by_room(inputs, transport)
    elif action == 'count_by_item':
        return _count_by_item(inputs, transport)
    elif action == 'counts_by_room':
        return _counts_by_room(inputs, transport)
    else:
        return {'ok': False, 'error': 'unknown action', 'status': 400}
