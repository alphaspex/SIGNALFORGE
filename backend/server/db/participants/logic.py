import os
import sqlite3
import uuid
from datetime import datetime, timezone

TABLE = 'participants'
ROLES = ('owner', 'moderator', 'participant', 'observer')
CLOSED_PHASES = ('closed', 'finalized', 'expired')
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
ROUTES = {
    'create_participant': 'Create participant and return row',
    'create_participant_checked': 'Atomically check room capacity/phase/expiry and create participant',
    'get_by_session': 'Get participant by session_token or None',
    'get_by_id': 'Get participant by id or None',
    'get_by_id_in_room': 'Get participant by id in room or None',
    'list_by_room': 'List participants for room ordered by created_at ASC, id ASC',
    'count_by_room': 'Count participants for room',
    'promote_to_moderator': 'Atomically promote participant to moderator',
}
RULES = [
    'Parameterized queries only',
    'Never log session_token or payloads containing it',
    'No outbound calls',
]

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
    _init(conn)  # existing schema initializer in this file (named _init, not _init_schema); idempotent CREATE IF NOT EXISTS, safe if handle/module-init also call it
    conn.commit()
    return conn

def _init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS participants (id TEXT PRIMARY KEY, room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE, session_token TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('owner','moderator','participant','observer')), created_at TEXT NOT NULL)")
    conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS idx_participants_session_token ON participants(session_token)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_participants_room ON participants(room_id)')
    conn.execute('CREATE INDEX IF NOT EXISTS idx_participants_room_created ON participants(room_id, created_at)')

def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

def _parse_dt(value):
    if not value or not isinstance(value, str):
        return None
    try:
        v = value.strip()
        if v.endswith('Z'):
            v = v[:-1] + '+00:00'
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None

def _row(r):
    if r is None:
        return None
    return {'id': r['id'], 'room_id': r['room_id'], 'session_token': r['session_token'], 'display_name': r['display_name'], 'role': r['role'], 'created_at': r['created_at']}

def _err(code, message):
    return {'error': message, 'code': code}

def _participant_result(row=None, code=201, error=''):
    try:
        code_int = int(code)
    except Exception:
        code_int = 500
    err_str = error if isinstance(error, str) else str(error or '')
    def _s(k):
        if isinstance(row, dict):
            v = row.get(k)
            if v is None:
                return ''
            return v if isinstance(v, str) else str(v)
        return ''
    return {'code?': code_int, 'error?': err_str, 'created_at': _s('created_at'), 'display_name': _s('display_name'), 'id': _s('id'), 'role': _s('role'), 'room_id': _s('room_id'), 'session_token': _s('session_token')}

def _participant_error(err_dict):
    if isinstance(err_dict, dict):
        try:
            code_int = int(err_dict.get('code?', err_dict.get('code', 500)))
        except Exception:
            code_int = 500
        err_val = err_dict.get('error?', err_dict.get('error', 'internal error'))
        err_str = err_val if isinstance(err_val, str) and err_val else str(err_val or 'internal error')
        return _participant_result(None, code=code_int, error=err_str)
    return _participant_result(None, code=500, error='internal error')

def _checked_result(row=None, code=201, error='', echo=None):
    try:
        code_int = int(code)
    except Exception:
        code_int = 500
    err_str = error if isinstance(error, str) else str(error or '')
    def _s(k):
        if isinstance(row, dict):
            v = row.get(k)
            if v is not None:
                return v if isinstance(v, str) else str(v)
        if isinstance(echo, dict):
            v = echo.get(k)
            if v is None:
                return ''
            return v if isinstance(v, str) else str(v)
        return ''
    return {'id': _s('id'), 'created_at': _s('created_at'), 'display_name': _s('display_name'), 'role': _s('role'), 'room_id': _s('room_id'), 'session_token': _s('session_token'), 'code': code_int, 'error': err_str}

def _checked_error(err_dict, echo=None):
    if isinstance(err_dict, dict):
        try:
            code_int = int(err_dict.get('code', err_dict.get('code?', 500)))
        except Exception:
            code_int = 500
        err_val = err_dict.get('error', err_dict.get('error?', 'internal error'))
        err_str = err_val if isinstance(err_val, str) and err_val else str(err_val or 'internal error')
        return _checked_result(None, code=code_int, error=err_str, echo=echo)
    return _checked_result(None, code=500, error='internal error', echo=echo)

def _clean(v):
    return v.strip() if isinstance(v, str) else v

def _validate_create(inputs):
    room_id = _clean(inputs.get('room_id'))
    session_token = _clean(inputs.get('session_token'))
    display_name = _clean(inputs.get('display_name'))
    role = _clean(inputs.get('role'))
    if not isinstance(room_id, str) or not room_id:
        return None, _err(400, 'room_id is required')
    if not isinstance(session_token, str) or not session_token:
        return None, _err(400, 'session_token is required')
    if not isinstance(display_name, str) or not display_name:
        return None, _err(400, 'display_name is required')
    if role not in ROLES:
        return None, _err(400, 'role must be one of owner, moderator, participant, observer')
    return (room_id, session_token, display_name, role), None

def _integrity_error(exc):
    msg = str(exc)
    if 'UNIQUE' in msg and 'session_token' in msg:
        return _err(409, 'session_token already exists')
    if 'FOREIGN KEY' in msg:
        return _err(404, 'room not found')
    if 'UNIQUE' in msg:
        return _err(409, 'duplicate participant')
    return _err(400, 'integrity error')

def _insert(conn, room_id, session_token, display_name, role):
    pid = str(uuid.uuid4())
    created_at = _now_iso()
    conn.execute('INSERT INTO participants (id, room_id, display_name, role, session_token, created_at) VALUES (?, ?, ?, ?, ?, ?)', (pid, room_id, display_name, role, session_token, created_at))
    return pid

def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = transport.get('action') or inputs.get('action')
    conn = _connect()
    try:
        _init(conn)
        if action == 'create_participant':
            vals, err = _validate_create(inputs)
            if err:
                return _participant_error(err)
            room_id, session_token, display_name, role = vals
            try:
                conn.execute('BEGIN IMMEDIATE')
                pid = _insert(conn, room_id, session_token, display_name, role)
                conn.execute('COMMIT')
                r = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE id = ?', (pid,)).fetchone()
                row = _row(r)
                if row is None:
                    return _participant_result(None, code=500, error='internal error')
                return _participant_result(row, code=201, error='')
            except sqlite3.IntegrityError as e:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                return _participant_error(_integrity_error(e))
            except Exception as e:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                return _participant_result(None, code=500, error=str(e) or 'internal error')
        elif action == 'create_participant_checked':
            def _echo_from_inputs():
                e = {}
                for _k in ('display_name', 'role', 'room_id', 'session_token'):
                    _v = inputs.get(_k)
                    e[_k] = _v.strip() if isinstance(_v, str) else ''
                return e
            vals, err = _validate_create(inputs)
            if err:
                return _checked_error(err, echo=_echo_from_inputs())
            room_id, session_token, display_name, role = vals
            _echo = {'display_name': display_name, 'role': role, 'room_id': room_id, 'session_token': session_token}
            try:
                conn.execute('BEGIN IMMEDIATE')
                room = conn.execute('SELECT id, capacity, phase, expires_at FROM rooms WHERE id = ?', (room_id,)).fetchone()
                if room is None:
                    conn.execute('ROLLBACK')
                    return _checked_result(None, code=404, error='room not found', echo=_echo)
                phase = room['phase']
                if isinstance(phase, str) and phase.strip().lower() in CLOSED_PHASES:
                    conn.execute('ROLLBACK')
                    return _checked_result(None, code=409, error='room is closed', echo=_echo)
                expires_at = room['expires_at']
                exp_dt = _parse_dt(expires_at)
                now_dt = datetime.now(timezone.utc)
                if exp_dt is not None and exp_dt <= now_dt:
                    conn.execute('ROLLBACK')
                    return _checked_result(None, code=409, error='room is expired', echo=_echo)
                if exp_dt is None and isinstance(expires_at, str) and expires_at.strip() and expires_at.strip() <= _now_iso():
                    conn.execute('ROLLBACK')
                    return _checked_result(None, code=409, error='room is expired', echo=_echo)
                capacity = room['capacity']
                if capacity is not None:
                    cnt = conn.execute('SELECT COUNT(*) AS c FROM participants WHERE room_id = ?', (room_id,)).fetchone()['c']
                    if cnt >= capacity:
                        conn.execute('ROLLBACK')
                        return _checked_result(None, code=409, error='room is at capacity', echo=_echo)
                pid = _insert(conn, room_id, session_token, display_name, role)
                conn.execute('COMMIT')
                r = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE id = ?', (pid,)).fetchone()
                row = _row(r)
                if row is None:
                    return _checked_result(None, code=500, error='internal error', echo=_echo)
                return _checked_result(row, code=201, error='', echo=_echo)
            except sqlite3.IntegrityError as e:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                return _checked_error(_integrity_error(e), echo=_echo)
            except sqlite3.OperationalError as e:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                if 'rooms' in str(e) and 'no such table' in str(e):
                    return _checked_result(None, code=404, error='room not found', echo=_echo)
                return _checked_result(None, code=500, error=str(e) or 'internal error', echo=_echo)
            except Exception as e:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                return _checked_result(None, code=500, error=str(e) or 'internal error', echo=_echo)
        elif action == 'get_by_session':
            token = _clean(inputs.get('session_token'))
            if not isinstance(token, str) or not token:
                return {'code': 400, 'error': 'session_token is required', 'participant': None}
            r = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE session_token = ?', (token,)).fetchone()
            row = _row(r)
            if row is None:
                return {'code': 404, 'error': 'participant not found', 'participant': None}
            return {'code': 200, 'error': '', 'id': row['id'], 'room_id': row['room_id'], 'display_name': row['display_name'], 'role': row['role'], 'session_token': row['session_token'], 'created_at': row['created_at'], 'participant': row}
        elif action == 'get_by_id':
            pid = _clean(inputs.get('participant_id') or inputs.get('id'))
            if not isinstance(pid, str) or not pid:
                return _err(400, 'participant_id is required')
            r = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE id = ?', (pid,)).fetchone()
            row = _row(r)
            return row if row is not None else {'participant': None}
        elif action == 'get_by_id_in_room':
            room_id = _clean(inputs.get('room_id'))
            pid = _clean(inputs.get('participant_id') or inputs.get('id'))
            if not isinstance(room_id, str) or not room_id:
                return _err(400, 'room_id is required')
            if not isinstance(pid, str) or not pid:
                return _err(400, 'participant_id is required')
            r = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE room_id = ? AND id = ?', (room_id, pid)).fetchone()
            row = _row(r)
            return row if row is not None else {'participant': None}
        elif action == 'list_by_room':
            room_id = _clean(inputs.get('room_id'))
            if not isinstance(room_id, str) or not room_id:
                return _err(400, 'room_id is required')
            rows = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE room_id = ? ORDER BY created_at ASC, id ASC', (room_id,)).fetchall()
            return {'participants': [_row(r) for r in rows]}
        elif action == 'count_by_room':
            room_id = _clean(inputs.get('room_id'))
            if not isinstance(room_id, str) or not room_id:
                return _err(400, 'room_id is required')
            cnt = conn.execute('SELECT COUNT(*) AS c FROM participants WHERE room_id = ?', (room_id,)).fetchone()['c']
            return {'count': int(cnt)}
        elif action == 'promote_to_moderator':
            room_id = _clean(inputs.get('room_id'))
            pid = _clean(inputs.get('participant_id') or inputs.get('id'))
            if not isinstance(room_id, str) or not room_id:
                return _participant_result(None, code=400, error='room_id is required')
            if not isinstance(pid, str) or not pid:
                return _participant_result(None, code=400, error='participant_id is required')
            try:
                conn.execute('BEGIN IMMEDIATE')
                r = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE room_id = ? AND id = ?', (room_id, pid)).fetchone()
                if r is None:
                    conn.execute('ROLLBACK')
                    return _participant_result(None, code=404, error='participant not found')
                if r['role'] != 'participant':
                    conn.execute('ROLLBACK')
                    return _participant_result(None, code=409, error='participant role is not participant')
                conn.execute("UPDATE participants SET role = 'moderator' WHERE room_id = ? AND id = ? AND role = 'participant'", (room_id, pid))
                r2 = conn.execute('SELECT id, room_id, session_token, display_name, role, created_at FROM participants WHERE room_id = ? AND id = ?', (room_id, pid)).fetchone()
                conn.execute('COMMIT')
                return _participant_result(_row(r2), code=200, error='')
            except Exception as e:
                try:
                    conn.execute('ROLLBACK')
                except Exception:
                    pass
                return _participant_result(None, code=500, error=str(e) or 'internal error')
        else:
            return _err(400, 'unknown action')
    finally:
        conn.close()

try:
    _c = _connect()
    try:
        _init(_c)
    finally:
        _c.close()
except Exception:
    pass
# AUDIT-ONLY verified: no plain-vs-'?' mismatch on create_room owner path; no behavior change.
# AUDIT: persisted-token -> get_by_session round-trip verified by inspection (lines 105-137,146-237); strip-only, parameterized, no semantic/bridge change.
