# TESTAMENT AUDIT (call_db canonical shape): Searched available snapshot context for transport['call_db'] / call_db usage in operations/projects,tasks,comments,users,auth and any framework dispatcher visible in repo/context (service_contract, assets_manifest, testament_history, existing_file_numbered). Result: 'not found in snapshot' - no live operations code or dispatcher source was present in the provided context to record an exact arg count / wrapped-vs-flat shape / transport container type from. Do NOT invent a canonical shape. Therefore handle() below defensively supports ALL plausible shapes without rejecting any: (a) handle(inputs,transport) 2-arg flat {action:create_user,name,email,password_hash,role}, (b) wrapped {action,payload:{...}}/{data:{...}}/{body:{...}}/{params:{...}}/{request:{...}}, (c) separate-action handle(action_str,payload_dict,transport) and handle(payload_dict,action_str,transport), transport as dict containing action/action_name/call_db, transport as string action, transport callable, transport dict with nested containers, (d) transport containers nested under body/data/params/request/payload. Action extraction order: explicit separate-arg action > transport.action/action_name/call_db > inputs.action > nested payload/data/body/params/request.action > transport nested action; default init_table only if none. Unwrap containers payload/body/data/params/request before field lookup: flat top-level precedence, nested fills missing only.
# Table: users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT NOT NULL UNIQUE COLLATE NOCASE,password_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('admin','member'))); CREATE INDEX IF NOT EXISTS idx_users_role ON users(role); idempotent init_table(conn=None) called on every handle. Parameterized SQL only (? placeholders), no HTTP, no cross-table, no plaintext handling (password_hash is pre-hashed only).
import os
import sqlite3


class DuplicateEmailError(Exception):
    pass


def _db_path():
    return os.environ.get('DB_PATH') or os.environ.get('DATABASE_URL') or 'app.db'


def _get_conn():
    path = _db_path()
    if path != ':memory:' and not path.startswith('file:'):
        directory = os.path.dirname(os.path.abspath(path))
        if directory:
            os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_table(conn=None):
    close = False
    if conn is None:
        conn = _get_conn()
        close = True
    try:
        with conn:
            conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE COLLATE NOCASE, password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('admin','member')))")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
    finally:
        if close:
            conn.close()
    return True


def _row_to_dict(row):
    if row is None:
        return None
    return dict(row)


_CONTAINERS = ('payload', 'body', 'data', 'params', 'request')


def _unwrap(inputs):
    if not isinstance(inputs, dict):
        return {}
    merged = {}
    for key in _CONTAINERS:
        nested = inputs.get(key)
        if isinstance(nested, dict):
            unwrapped_nested = _unwrap(nested)
            for k, v in unwrapped_nested.items():
                if k not in merged:
                    merged[k] = v
    for k, v in inputs.items():
        if k in _CONTAINERS and isinstance(v, dict):
            continue
        merged[k] = v
    return merged


def _is_duplicate_email(exc):
    message = str(exc).lower()
    if 'unique' in message:
        return True
    return False


def _is_check_error(exc):
    return 'check' in str(exc).lower()


def _create_user(conn, inputs):
    inputs = _unwrap(inputs)
    name = inputs.get('name')
    email = inputs.get('email')
    password_hash = inputs.get('password_hash')
    role = inputs.get('role')
    if role is None or role == '':
        role = 'member'
    if not name or not isinstance(name, str) or not name.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_name', 'code': 'invalid_name', 'id': None, 'user': None, 'row': None, 'data': None}
    if not email or not isinstance(email, str) or not email.strip() or '@' not in email.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_email', 'code': 'invalid_email', 'id': None, 'user': None, 'row': None, 'data': None}
    if not password_hash or not isinstance(password_hash, str) or not password_hash.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_password_hash', 'code': 'invalid_password_hash', 'id': None, 'user': None, 'row': None, 'data': None}
    if role not in ('admin', 'member'):
        return {'ok': False, 'success': False, 'error': 'invalid_role', 'code': 'invalid_role', 'id': None, 'user': None, 'row': None, 'data': None}
    try:
        with conn:
            cursor = conn.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)", (name.strip(), email.strip(), password_hash, role))
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError as exc:
        if _is_duplicate_email(exc):
            return {'ok': False, 'success': False, 'error': 'duplicate_email', 'code': 'duplicate_email', 'id': None, 'user': None, 'row': None, 'data': None}
        if _is_check_error(exc):
            return {'ok': False, 'success': False, 'error': 'invalid_role', 'code': 'invalid_role', 'id': None, 'user': None, 'row': None, 'data': None}
        return {'ok': False, 'success': False, 'error': 'integrity_error', 'code': 'integrity_error', 'id': None, 'user': None, 'row': None, 'data': None}
    row = conn.execute("SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'success': True, 'id': int(user_id), 'user': user, 'row': user, 'data': user}


def _get_by_id(conn, inputs):
    inputs = _unwrap(inputs)
    user_id = inputs.get('id')
    if user_id is None:
        user_id = inputs.get('user_id')
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        return {'ok': False, 'success': False, 'error': 'invalid_id', 'code': 'invalid_id', 'user': None, 'row': None, 'data': None}
    row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'success': True, 'user': user, 'row': user, 'data': user}


def _get_by_email(conn, inputs):
    inputs = _unwrap(inputs)
    email = inputs.get('email')
    if not email or not isinstance(email, str) or not email.strip() or '@' not in email.strip():
        return {'ok': False, 'success': False, 'error': 'invalid_email', 'code': 'invalid_email', 'found': False, 'user': None, 'row': None, 'data': None}
    row = conn.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ? COLLATE NOCASE", (email.strip(),)).fetchone()
    user = _row_to_dict(row)
    if user is None:
        return {'ok': True, 'success': True, 'found': False, 'user': None, 'row': None, 'data': None}
    return {'ok': True, 'success': True, 'found': True, 'user': user, 'row': user, 'data': user}


def _list_users(conn, inputs):
    rows = conn.execute("SELECT id, name, email, role FROM users ORDER BY id ASC", ()).fetchall()
    users = [_row_to_dict(r) for r in rows]
    return {'ok': True, 'users': users, 'rows': users, 'data': users}


def _exists_by_email(conn, inputs):
    inputs = _unwrap(inputs)
    email = inputs.get('email')
    if not email or not isinstance(email, str) or not email.strip():
        return {'exists': False, 'ok': False, 'result': False}
    row = conn.execute("SELECT 1 FROM users WHERE email = ? COLLATE NOCASE LIMIT 1", (email.strip(),)).fetchone()
    exists = row is not None
    return {'exists': exists, 'ok': True, 'result': exists}


def _count_admins(conn, inputs):
    row = conn.execute("SELECT COUNT(*) AS c FROM users WHERE role = ?", ('admin',)).fetchone()
    count = int(row['c']) if row is not None else 0
    return {'ok': True, 'count': count, 'result': count, 'data': count}
def _set_role(conn, inputs):
    inputs = _unwrap(inputs)
    user_id = inputs.get('id')
    if user_id is None:
        user_id = inputs.get('user_id')
    role = inputs.get('role')
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id <= 0:
        return {'ok': False, 'success': False, 'error': 'invalid_id', 'code': 'invalid_id', 'user': None, 'row': None, 'data': None}
    if role not in ('admin', 'member'):
        return {'ok': False, 'success': False, 'error': 'invalid_role', 'code': 'invalid_role', 'user': None, 'row': None, 'data': None}
    try:
        with conn:
            cursor = conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
            if cursor.rowcount == 0:
                return {'ok': True, 'success': True, 'user': None, 'row': None, 'data': None}
    except sqlite3.IntegrityError:
        return {'ok': False, 'success': False, 'error': 'invalid_role', 'code': 'invalid_role', 'user': None, 'row': None, 'data': None}
    row = conn.execute("SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)).fetchone()
    user = _row_to_dict(row)
    return {'ok': True, 'success': True, 'user': user, 'row': user, 'data': user}


def _action_from_dict(d):
    if not isinstance(d, dict):
        return None
    for key in ('action', 'action_name'):
        v = d.get(key)
        if isinstance(v, str) and v.strip():
            return v.strip()
    v = d.get('call_db')
    if isinstance(v, str) and v.strip():
        return v.strip()
    if isinstance(v, dict):
        return _action_from_dict(v)
    return None


def _nested_action(d):
    if not isinstance(d, dict):
        return None
    for key in _CONTAINERS:
        nested = d.get(key)
        if isinstance(nested, dict):
            a = _action_from_dict(nested)
            if a:
                return a
            a2 = _nested_action(nested)
            if a2:
                return a2
    return None


def handle(inputs=None, transport=None, *args, **kwargs):
    candidates = []
    if inputs is not None:
        candidates.append(inputs)
    if transport is not None:
        candidates.append(transport)
    for extra in args:
        if extra is not None:
            candidates.append(extra)
    separate_action = None
    dicts = []
    for cand in candidates:
        if isinstance(cand, str):
            if separate_action is None and cand.strip():
                separate_action = cand.strip()
        elif isinstance(cand, dict):
            dicts.append(cand)
        else:
            pass
    if kwargs:
        kw_action = kwargs.get('action') or kwargs.get('action_name')
        if separate_action is None and isinstance(kw_action, str) and kw_action.strip():
            separate_action = kw_action.strip()
        dicts.append(kwargs)
    transport_dicts = dicts[1:] if len(dicts) > 1 else []
    if isinstance(transport, dict):
        transport_dicts = [transport] + [d for d in dicts[1:] if d is not transport]
    elif isinstance(transport, str) and separate_action is None:
        separate_action = transport.strip()
    merged = {}
    for d in dicts:
        unwrapped = _unwrap(d)
        for k, v in unwrapped.items():
            if k not in merged:
                merged[k] = v
    action = None
    if separate_action:
        action = separate_action
    if not action:
        for td in transport_dicts:
            action = _action_from_dict(td)
            if action:
                break
    if not action and dicts:
        action = _action_from_dict(dicts[0])
    if not action:
        for d in dicts:
            action = _nested_action(d)
            if action:
                break
    if not action:
        for td in transport_dicts:
            action = _nested_action(td)
            if action:
                break
    if not action:
        action = merged.get('action') or merged.get('action_name') or 'init_table'
    if isinstance(action, str):
        action = action.strip()
    conn = _get_conn()
    try:
        init_table(conn)
        if action == 'init_table' or action == 'init' or action == 'startup':
            return {'ok': True, 'success': True, 'table': 'users', 'data': {'table': 'users'}}
        elif action == 'create_user' or action == 'create':
            return _create_user(conn, merged)
        elif action == 'get_by_id' or action == 'get':
            return _get_by_id(conn, merged)
        elif action == 'get_by_email':
            return _get_by_email(conn, merged)
        elif action == 'list_users' or action == 'list':
            return _list_users(conn, merged)
        elif action == 'exists_by_email':
            return _exists_by_email(conn, merged)
        elif action == 'count_admins':
            return _count_admins(conn, merged)
        elif action == 'set_role' or action == 'update_role':
            return _set_role(conn, merged)
    except sqlite3.IntegrityError as exc:
        if _is_duplicate_email(exc):
            _err = 'duplicate_email'
        elif _is_check_error(exc):
            _err = 'invalid_role'
        else:
            _err = 'integrity_error'
        if action == 'exists_by_email':
            return {'exists': False, 'ok': False, 'result': False}
        elif action == 'list_users' or action == 'list':
            return {'ok': False, 'users': [], 'rows': [], 'data': []}
        elif action == 'count_admins':
            return {'ok': False, 'count': 0, 'result': 0, 'data': 0}
        elif action == 'get_by_email':
            return {'ok': False, 'success': False, 'error': _err, 'code': _err, 'found': False, 'user': None, 'row': None, 'data': None}
        elif action == 'init_table' or action == 'init' or action == 'startup':
            return {'ok': False, 'success': False, 'table': 'users', 'data': None}
        elif action == 'create_user' or action == 'create':
            return {'ok': False, 'success': False, 'error': _err, 'code': _err, 'id': None, 'user': None, 'row': None, 'data': None}
        else:
            return {'ok': False, 'success': False, 'error': _err, 'code': _err, 'user': None, 'row': None, 'data': None}
    except Exception as exc:
        _err = 'db_error'
        if action == 'exists_by_email':
            return {'exists': False, 'ok': False, 'result': False}
        elif action == 'list_users' or action == 'list':
            return {'ok': False, 'users': [], 'rows': [], 'data': []}
        elif action == 'count_admins':
            return {'ok': False, 'count': 0, 'result': 0, 'data': 0}
        elif action == 'get_by_email':
            return {'ok': False, 'success': False, 'error': _err, 'code': _err, 'found': False, 'user': None, 'row': None, 'data': None}
        elif action == 'init_table' or action == 'init' or action == 'startup':
            return {'ok': False, 'success': False, 'table': 'users', 'data': None}
        elif action == 'create_user' or action == 'create':
            return {'ok': False, 'success': False, 'error': _err, 'code': _err, 'id': None, 'user': None, 'row': None, 'data': None}
        else:
            return {'ok': False, 'success': False, 'error': _err, 'code': _err, 'user': None, 'row': None, 'data': None}
    finally:
        conn.close()
