import json
import os
import sqlite3
import threading
import uuid

ROUTES = {}
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
RULES = [
    'Parameterized queries only',
    'Atomic transactions; batch inserts are all-or-nothing',
    'Idempotent schema initialization on first use',
    'Foreign-key enforcement enabled when supported',
    'Only event_types in the CHECK list are accepted',
    'Rejected bid/vote attempts are not logged except explicit append_event with an existing type',
]

EVENT_TYPES = ('room_created', 'participant_joined', 'role_changed', 'item_submitted', 'item_removed', 'bid_placed', 'vote_cast', 'phase_changed', 'bidding_locked', 'voting_locked', 'room_closed', 'finalized', 'room_expired')

_SCHEMA_SQL = "CREATE TABLE IF NOT EXISTS audit_events (id TEXT PRIMARY KEY, room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, actor_participant_id TEXT NULL REFERENCES participants(id) ON DELETE SET NULL, actor_display_name TEXT NOT NULL DEFAULT '', event_type TEXT NOT NULL CHECK(event_type IN ('room_created','participant_joined','role_changed','item_submitted','item_removed','bid_placed','vote_cast','phase_changed','bidding_locked','voting_locked','room_closed','finalized','room_expired')), details_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL)"
_INDEX_SQL = 'CREATE INDEX IF NOT EXISTS idx_audit_room_created ON audit_events(room_id, created_at, id)'
_lock = threading.Lock()
_initialized = False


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


_get_conn = _connect


def _ensure_schema(conn):
    global _initialized
    conn.execute(_SCHEMA_SQL)
    conn.execute(_INDEX_SQL)
    conn.commit()
    _initialized = True


def _init_schema():
    global _initialized
    if _initialized:
        return
    with _lock:
        if _initialized:
            return
        conn = _get_conn()
        try:
            _ensure_schema(conn)
        finally:
            conn.close()


try:
    _init_schema()
except Exception:
    pass


def _validate_event(raw):
    if not isinstance(raw, dict):
        return None, {'error': 'invalid_event', 'detail': 'event must be an object'}
    room_id = raw.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return None, {'error': 'invalid_room_id', 'detail': 'room_id is required and must be a non-empty string'}
    actor_participant_id = raw.get('actor_participant_id', None)
    if actor_participant_id is not None:
        if not isinstance(actor_participant_id, str):
            return None, {'error': 'invalid_actor_participant_id', 'detail': 'actor_participant_id must be a string or null'}
        if not actor_participant_id.strip():
            actor_participant_id = None
    actor_display_name = raw.get('actor_display_name', '')
    if actor_display_name is None:
        actor_display_name = ''
    if not isinstance(actor_display_name, str):
        return None, {'error': 'invalid_actor_display_name', 'detail': 'actor_display_name must be a string'}
    event_type = raw.get('event_type')
    if not isinstance(event_type, str) or event_type not in EVENT_TYPES:
        return None, {'error': 'invalid_event_type', 'detail': 'event_type is required and must be in the allowed list', 'allowed_event_types': list(EVENT_TYPES)}
    details = raw.get('details', {})
    if details is None:
        details = {}
    if not isinstance(details, dict):
        return None, {'error': 'invalid_details', 'detail': 'details must be an object'}
    created_at = raw.get('created_at')
    if not isinstance(created_at, str) or not created_at.strip():
        return None, {'error': 'invalid_created_at', 'detail': 'created_at is required and must be a non-empty string'}
    normalized = {
        'room_id': room_id,
        'actor_participant_id': actor_participant_id,
        'actor_display_name': actor_display_name,
        'event_type': event_type,
        'details': details,
        'created_at': created_at,
    }
    return normalized, None


def _stored_row(event_id, normalized):
    details_json = json.dumps(normalized['details'], ensure_ascii=False)
    return {
        'id': event_id,
        'room_id': normalized['room_id'],
        'actor_participant_id': normalized['actor_participant_id'],
        'actor_display_name': normalized['actor_display_name'],
        'event_type': normalized['event_type'],
        'details_json': details_json,
        'details': normalized['details'],
        'created_at': normalized['created_at'],
    }


def _append_event(inputs):
    normalized, error = _validate_event(inputs)
    if error:
        return error
    event_id = str(uuid.uuid4())
    row = _stored_row(event_id, normalized)
    conn = _get_conn()
    try:
        _ensure_schema(conn)
        with conn:
            conn.execute('INSERT INTO audit_events (id, room_id, actor_participant_id, actor_display_name, event_type, details_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)', (row['id'], row['room_id'], row['actor_participant_id'], row['actor_display_name'], row['event_type'], row['details_json'], row['created_at']))
    except sqlite3.Error as exc:
        return {'error': 'insert_failed', 'detail': str(exc)}
    except Exception as exc:
        return {'error': 'insert_failed', 'detail': str(exc)}
    finally:
        conn.close()
    return row


def _append_events_batch(inputs):
    events = inputs.get('events')
    if not isinstance(events, list) or len(events) == 0:
        return {'error': 'invalid_events', 'detail': 'events is required and must be a non-empty list'}
    normalized_list = []
    for index, raw in enumerate(events):
        normalized, error = _validate_event(raw)
        if error:
            result = dict(error)
            result['index'] = index
            return result
        normalized_list.append(normalized)
    rows = []
    for normalized in normalized_list:
        rows.append(_stored_row(str(uuid.uuid4()), normalized))
    conn = _get_conn()
    try:
        _ensure_schema(conn)
        with conn:
            for row in rows:
                conn.execute('INSERT INTO audit_events (id, room_id, actor_participant_id, actor_display_name, event_type, details_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)', (row['id'], row['room_id'], row['actor_participant_id'], row['actor_display_name'], row['event_type'], row['details_json'], row['created_at']))
    except sqlite3.Error as exc:
        return {'error': 'insert_failed', 'detail': str(exc)}
    except Exception as exc:
        return {'error': 'insert_failed', 'detail': str(exc)}
    finally:
        conn.close()
    return rows


def _list_by_room(inputs):
    room_id = inputs.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return {'error': 'invalid_room_id', 'detail': 'room_id is required and must be a non-empty string'}
    conn = _get_conn()
    try:
        _ensure_schema(conn)
        cursor = conn.execute('SELECT id, room_id, actor_participant_id, actor_display_name, event_type, details_json, created_at FROM audit_events WHERE room_id = ? ORDER BY created_at ASC, id ASC', (room_id,))
        records = cursor.fetchall()
    except sqlite3.Error as exc:
        return {'error': 'query_failed', 'detail': str(exc)}
    except Exception as exc:
        return {'error': 'query_failed', 'detail': str(exc)}
    finally:
        conn.close()
    results = []
    for record in records:
        details_json = record['details_json']
        try:
            details = json.loads(details_json) if details_json else {}
            if not isinstance(details, dict):
                details = {}
        except Exception:
            details = {}
        results.append({
            'id': record['id'],
            'room_id': record['room_id'],
            'actor_participant_id': record['actor_participant_id'],
            'actor_display_name': record['actor_display_name'],
            'event_type': record['event_type'],
            'details_json': details_json,
            'details': details,
            'created_at': record['created_at'],
        })
    return results


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    try:
        if action == 'append_event':
            return _append_event(inputs)
        if action == 'append_events_batch':
            return _append_events_batch(inputs)
        if action == 'list_by_room':
            return _list_by_room(inputs)
        return {'error': 'unknown_action', 'action': action}
    except Exception as exc:
        return {'error': 'internal_error', 'detail': str(exc), 'action': action}
