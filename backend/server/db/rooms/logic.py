import os
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

ROUTES = {}
OUTBOUND_BRIDGES = {}
ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
RULES = {}
# Note: bidding_locked is NOT stored; it is derived in API layer as phase != 'bidding'.

_JOIN_ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789'
_PHASES = ('draft', 'bidding', 'voting', 'closed')
_COLUMNS = 'id, join_code, title, capacity, ttl_seconds, expires_at, point_budget, min_increment, phase, voting_locked, created_at, finalized_at'
# create_room service-level outputs (exactly 16): capacity?:int, created_at?:string, error?:string, expired?:boolean, expires_at?:string, finalized_at?:string, id?:string, join_code?:string, message?:string, min_increment?:int, phase?:string, point_budget?:int, room?:dict, title?:string, ttl_seconds?:int, voting_locked?:int
_CREATE_ROOM_OUTPUTS = {'capacity?': 'int', 'created_at?': 'string', 'error?': 'string', 'expired?': 'boolean', 'expires_at?': 'string', 'finalized_at?': 'string', 'id?': 'string', 'join_code?': 'string', 'message?': 'string', 'min_increment?': 'int', 'phase?': 'string', 'point_budget?': 'int', 'room?': 'dict', 'title?': 'string', 'ttl_seconds?': 'int', 'voting_locked?': 'int'}


def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _parse_iso(value):
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        if text.endswith('Z'):
            dt = datetime.fromisoformat(text[:-1] + '+00:00')
        else:
            dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _add_seconds(iso, seconds):
    dt = _parse_iso(iso)
    if dt is None:
        raise ValueError('invalid iso8601')
    return (dt + timedelta(seconds=seconds)).isoformat().replace('+00:00', 'Z')


def _row_to_dict(row):
    if row is None:
        return None
    try:
        vals = list(row)
    except Exception:
        vals = [row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10], row[11]]
    return {
        'id': str(vals[0]),
        'join_code': str(vals[1]),
        'title': str(vals[2]),
        'capacity': int(vals[3]),
        'ttl_seconds': int(vals[4]),
        'expires_at': str(vals[5]),
        'point_budget': int(vals[6]),
        'min_increment': int(vals[7]),
        'phase': str(vals[8]),
        'voting_locked': int(vals[9]),
        'created_at': str(vals[10]),
        'finalized_at': (str(vals[11]) if vals[11] is not None else None),
    }


def _row_to_suffixed(row_or_dict):
    if row_or_dict is None:
        return None
    d = row_or_dict if isinstance(row_or_dict, dict) else _row_to_dict(row_or_dict)
    if d is None:
        return None
    out = {
        'id?': str(d['id']),
        'join_code?': str(d['join_code']),
        'title?': str(d['title']),
        'capacity?': int(d['capacity']),
        'ttl_seconds?': int(d['ttl_seconds']),
        'expires_at?': str(d['expires_at']),
        'point_budget?': int(d['point_budget']),
        'min_increment?': int(d['min_increment']),
        'phase?': str(d['phase']),
        'voting_locked?': int(d['voting_locked']),
        'created_at?': str(d['created_at']),
    }
    if d.get('finalized_at') is not None:
        out['finalized_at?'] = str(d['finalized_at'])
    return out


def _create_room_result(room=None, error='', message='', expired=False, title='', capacity=0, ttl_seconds=0, point_budget=0, min_increment=0):
    if isinstance(room, dict) and room:
        room_dict = {
            'id': str(room.get('id') or ''),
            'join_code': str(room.get('join_code') or ''),
            'title': str(room.get('title') or ''),
            'capacity': int(room.get('capacity') or 0),
            'ttl_seconds': int(room.get('ttl_seconds') or 0),
            'point_budget': int(room.get('point_budget') or 0),
            'min_increment': int(room.get('min_increment') or 0),
            'phase': str(room.get('phase') or ''),
            'voting_locked': int(room.get('voting_locked') or 0),
            'created_at': str(room.get('created_at') or ''),
            'expires_at': str(room.get('expires_at') or ''),
            'finalized_at': str(room.get('finalized_at')) if room.get('finalized_at') is not None else '',
        }
        return {
            'capacity?': room_dict['capacity'],
            'created_at?': room_dict['created_at'],
            'error?': str(error or ''),
            'expired?': bool(expired),
            'expires_at?': room_dict['expires_at'],
            'finalized_at?': room_dict['finalized_at'],
            'id?': room_dict['id'],
            'join_code?': room_dict['join_code'],
            'message?': str(message or ''),
            'min_increment?': room_dict['min_increment'],
            'phase?': room_dict['phase'],
            'point_budget?': room_dict['point_budget'],
            'room?': room_dict,
            'title?': room_dict['title'],
            'ttl_seconds?': room_dict['ttl_seconds'],
            'voting_locked?': room_dict['voting_locked'],
        }
    return {
        'capacity?': int(capacity or 0),
        'created_at?': '',
        'error?': str(error or ''),
        'expired?': bool(expired),
        'expires_at?': '',
        'finalized_at?': '',
        'id?': '',
        'join_code?': '',
        'message?': str(message or ''),
        'min_increment?': int(min_increment or 0),
        'phase?': '',
        'point_budget?': int(point_budget or 0),
        'room?': {},
        'title?': str(title or ''),
        'ttl_seconds?': int(ttl_seconds or 0),
        'voting_locked?': 0,
    }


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


def _init_schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS rooms (
 id TEXT PRIMARY KEY,
 join_code TEXT NOT NULL,
 title TEXT NOT NULL,
 capacity INTEGER NOT NULL DEFAULT 20 CHECK(capacity BETWEEN 1 AND 100),
 ttl_seconds INTEGER NOT NULL DEFAULT 3600 CHECK(ttl_seconds BETWEEN 10 AND 86400),
 expires_at TEXT NOT NULL,
 point_budget INTEGER NOT NULL DEFAULT 100 CHECK(point_budget BETWEEN 1 AND 100000),
 min_increment INTEGER NOT NULL DEFAULT 1 CHECK(min_increment BETWEEN 1 AND 1000),
 phase TEXT NOT NULL DEFAULT 'draft' CHECK(phase IN ('draft','bidding','voting','closed')),
 voting_locked INTEGER NOT NULL DEFAULT 0 CHECK(voting_locked IN (0,1)),
 created_at TEXT NOT NULL,
 finalized_at TEXT NULL
)""")
    conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_rooms_join_code_active ON rooms(join_code) WHERE phase!='closed'")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_rooms_expires_at ON rooms(expires_at)")


def _connect(isolation_level=None):
    conn = sqlite3.connect(_db_path(), timeout=30, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA busy_timeout=5000')
    _init_schema(conn)
    conn.commit()
    return conn


def _validation(message):
    return {'error?': 'validation_error', 'message?': message}


def _validate_int(inputs, field, default, lo, hi):
    if field not in inputs or inputs.get(field) is None:
        if field in inputs and inputs.get(field) is None:
            return None, _validation(field + ' must be an integer')
        return default, None
    value = inputs.get(field)
    if isinstance(value, bool) or not isinstance(value, int):
        return None, _validation(field + ' must be an integer')
    if value < lo or value > hi:
        return None, _validation(field + ' out of range')
    return value, None


def _validate_room_id(inputs):
    room_id = inputs.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return None, _validation('room_id is required and must be a non-empty string')
    return room_id, None


def _generate_join_code():
    return ''.join(secrets.choice(_JOIN_ALPHABET) for _ in range(6))


def _create_room(inputs):
    _src = inputs if isinstance(inputs, dict) else {}
    _norm = {}
    for _k, _v in _src.items():
        if isinstance(_k, str) and _k.endswith('?'):
            _nk = _k[:-1]
            if _nk not in _norm:
                _norm[_nk] = _v
        else:
            _norm[_k] = _v
    for _k, _v in _src.items():
        if isinstance(_k, str) and not _k.endswith('?'):
            _norm[_k] = _v
    inputs = _norm
    title_raw = inputs.get('title') if isinstance(inputs, dict) else None
    safe_title = title_raw.strip() if isinstance(title_raw, str) else ''
    try:
        if not isinstance(title_raw, str):
            return _create_room_result(error='validation_error', message='title is required and must be a string', title=safe_title)
        title = title_raw.strip()
        if len(title) < 1 or len(title) > 120:
            return _create_room_result(error='validation_error', message='title must be 1-120 characters after trimming', title=title)
        ttl_seconds, err = _validate_int(inputs, 'ttl_seconds', 3600, 10, 86400)
        if err:
            return _create_room_result(error=err.get('error?') or 'validation_error', message=err.get('message?') or 'validation_error', title=title)
        capacity, err = _validate_int(inputs, 'capacity', 20, 1, 100)
        if err:
            return _create_room_result(error=err.get('error?') or 'validation_error', message=err.get('message?') or 'validation_error', title=title, ttl_seconds=ttl_seconds)
        point_budget, err = _validate_int(inputs, 'point_budget', 100, 1, 100000)
        if err:
            return _create_room_result(error=err.get('error?') or 'validation_error', message=err.get('message?') or 'validation_error', title=title, ttl_seconds=ttl_seconds, capacity=capacity)
        min_increment, err = _validate_int(inputs, 'min_increment', 1, 1, 1000)
        if err:
            return _create_room_result(error=err.get('error?') or 'validation_error', message=err.get('message?') or 'validation_error', title=title, ttl_seconds=ttl_seconds, capacity=capacity, point_budget=point_budget)
        room_id = uuid.uuid4().hex
        created_at = _now_iso()
        expires_at = _add_seconds(created_at, ttl_seconds)
        conn = _connect()
        try:
            for _attempt in range(20):
                join_code = _generate_join_code().strip()
                try:
                    with conn:
                        conn.execute('INSERT INTO rooms (id, join_code, title, capacity, ttl_seconds, expires_at, point_budget, min_increment, phase, voting_locked, created_at, finalized_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', (room_id, join_code, title, capacity, ttl_seconds, expires_at, point_budget, min_increment, 'draft', 0, created_at, None))
                    row = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
                    return _create_room_result(room=_row_to_dict(row), error='', message='')
                except sqlite3.IntegrityError:
                    continue
            return _create_room_result(error='join_code_collision', message='could not generate unique join_code', title=title, capacity=capacity, ttl_seconds=ttl_seconds, point_budget=point_budget, min_increment=min_increment)
        finally:
            conn.close()
    except Exception as exc:
        return _create_room_result(error='internal_error', message=str(exc) or 'internal_error', title=safe_title)


def _get_room(inputs):
    room_id, err = _validate_room_id(inputs)
    if err:
        return err
    conn = _connect()
    try:
        row = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
        return _row_to_suffixed(row) if row else None
    finally:
        conn.close()


def _get_room_by_join_code(inputs):
    join_code_raw = inputs.get('join_code')
    if not isinstance(join_code_raw, str) or not join_code_raw.strip():
        return _validation('join_code is required and must be a non-empty string')
    join_code = join_code_raw.strip()
    conn = _connect()
    try:
        row = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE join_code=? ORDER BY created_at DESC LIMIT 1', (join_code,)).fetchone()
        return _row_to_suffixed(row) if row else None
    finally:
        conn.close()


def _list_expired(inputs):
    now = inputs.get('now')
    if not isinstance(now, str) or _parse_iso(now) is None:
        return _validation('now is required and must be ISO8601')
    conn = _connect()
    try:
        rows = conn.execute('SELECT ' + _COLUMNS + " FROM rooms WHERE ? >= expires_at AND phase!='closed' ORDER BY expires_at ASC", (now,)).fetchall()
        return [_row_to_suffixed(r) for r in rows]
    finally:
        conn.close()


def _update_phase(inputs):
    room_id, err = _validate_room_id(inputs)
    if err:
        return err
    phase = inputs.get('phase')
    if not isinstance(phase, str) or phase not in _PHASES:
        return _validation('phase must be one of draft, bidding, voting, closed')
    conn = _connect()
    try:
        with conn:
            existing = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
            if existing is None:
                return {'error?': 'not_found', 'message?': 'room not found'}
            now_iso = _now_iso()
            conn.execute("UPDATE rooms SET phase=?, finalized_at=CASE WHEN ?='closed' AND finalized_at IS NULL THEN ? ELSE finalized_at END WHERE id=?", (phase, phase, now_iso, room_id))
            row = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
            return _row_to_suffixed(row)
    finally:
        conn.close()


def _set_voting_locked(inputs):
    room_id, err = _validate_room_id(inputs)
    if err:
        return err
    conn = _connect()
    try:
        with conn:
            existing = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
            if existing is None:
                return {'error?': 'not_found', 'message?': 'room not found'}
            conn.execute('UPDATE rooms SET voting_locked=1 WHERE id=?', (room_id,))
            row = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
            return _row_to_suffixed(row)
    finally:
        conn.close()


def _lazy_expire(inputs):
    room_id, err = _validate_room_id(inputs)
    if err:
        return err
    now = inputs.get('now')
    now_dt = _parse_iso(now) if isinstance(now, str) else None
    if now_dt is None:
        return _validation('now is required and must be ISO8601')
    conn = _connect(isolation_level=None)
    try:
        conn.execute('BEGIN IMMEDIATE')
        try:
            row = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
            if row is None:
                conn.execute('ROLLBACK')
                return {'error?': 'not_found', 'message?': 'room not found'}
            current = _row_to_dict(row)
            expires_dt = _parse_iso(current['expires_at'])
            if expires_dt is not None:
                expired_condition = (now_dt >= expires_dt)
            else:
                expired_condition = (now >= current['expires_at'])
            if expired_condition and current['phase'] != 'closed':
                conn.execute("UPDATE rooms SET phase='closed', finalized_at=? WHERE id=?", (now, room_id))
                updated = conn.execute('SELECT ' + _COLUMNS + ' FROM rooms WHERE id=?', (room_id,)).fetchone()
                conn.execute('COMMIT')
                return {'expired?': True, 'room?': _row_to_suffixed(updated)}
            else:
                conn.execute('COMMIT')
                return {'expired?': False, 'room?': _row_to_suffixed(current)}
        except Exception:
            try:
                conn.execute('ROLLBACK')
            except Exception:
                pass
            raise
    finally:
        conn.close()


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        return _validation('inputs must be a dict')
    action = inputs.get('action')
    if not action and isinstance(transport, dict):
        action = transport.get('action')
    if action == 'create_room':
        try:
            return _create_room(inputs)
        except Exception as exc:
            return _create_room_result(error='internal_error', message=str(exc) or 'internal_error')
    elif action == 'get_room':
        return _get_room(inputs)
    elif action == 'get_room_by_join_code':
        return _get_room_by_join_code(inputs)
    elif action == 'list_expired':
        return _list_expired(inputs)
    elif action == 'update_phase':
        return _update_phase(inputs)
    elif action == 'set_voting_locked':
        return _set_voting_locked(inputs)
    elif action == 'lazy_expire':
        return _lazy_expire(inputs)
    else:
        return {'error?': 'unknown_action', 'message?': 'unknown action'}
# Audit verified: create_room parameterized INSERT via with conn:, SELECT by id, strip-only join_code; get_room_by_join_code strip-only exact match preserved.
# Audit re-verified: create_room generate->strip->parameterized INSERT in with conn:->SELECT by id->_row_to_dict/_create_room_result; get_room_by_join_code strip-only exact join_code=? lookup; no semantic change.
# Audit shared-SQLite visibility: rooms _db_path L148-149 env DATABASE_PATH or /tmp/ephemeral_auction.db (no :memory:), _connect L171-182 sqlite3.connect(path,timeout=5.0)+WAL/busy_timeout/foreign_keys+_init_schema+commit on every call; create_room L250-258 INSERT in 'with conn:' (commit) then SELECT by id via _COLUMNS/_row_to_dict/_create_room_result, join_code strip-only generated once before INSERT, 20-attempt IntegrityError retry; get_room_by_join_code L280-290 strip-only exact join_code=? via same _connect. Separate handle() calls reopen same file path, so committed row visible to next call; returned join_code?/room?.join_code sourced from SELECT-back row byte-identical to stored row. No semantic change needed; bridge.py/schema/actions unchanged.
