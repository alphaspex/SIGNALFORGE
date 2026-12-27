import os
import sqlite3

ROUTES = []
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = []
RULES = ['known_keys_theme_density_only_enforced_by_ops', 'defaults_system_comfortable']


def _db_path():
    return (
        os.environ.get('SETTINGS_DB_PATH')
        or os.environ.get('DB_PATH')
        or os.environ.get('DATABASE_PATH')
        or os.environ.get('TITANKRON_DB_PATH')
        or os.environ.get('SQLITE_PATH')
        or 'settings.db'
    )


def _get_conn():
    path = _db_path()
    if path != ':memory:' and '/' in path:
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _init_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
    conn.commit()


def _error(message):
    return {'error': message}


def _validate_key(key):
    if not isinstance(key, str) or key == '':
        return False
    return True


def _validate_value(value):
    if not isinstance(value, str):
        return False
    return True


def _get_all_map(conn):
    rows = conn.execute('SELECT key, value FROM settings ORDER BY key ASC').fetchall()
    return {row['key']: row['value'] for row in rows}


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = transport.get('action') or inputs.get('action')
    if not action or not isinstance(action, str):
        return _error('missing action')
    known_actions = {'get_all', 'get_setting', 'set_setting', 'ensure_defaults', 'set_many', 'clear_all', 'list_all'}
    if action not in known_actions:
        return _error('unknown action: ' + action)
    if action == 'get_setting':
        key = inputs.get('key')
        if not _validate_key(key):
            return _error('key must be a non-empty string')
    elif action == 'set_setting':
        key = inputs.get('key')
        if not _validate_key(key):
            return _error('key must be a non-empty string')
        if 'value' not in inputs or not _validate_value(inputs.get('value')):
            return _error('value must be a string')
    elif action == 'set_many':
        settings = inputs.get('settings')
        if not isinstance(settings, dict):
            return _error('settings must be a dict')
        for k, v in settings.items():
            if not _validate_key(k):
                return _error('settings keys must be non-empty strings')
            if not _validate_value(v):
                return _error('settings values must be strings')
    conn = None
    try:
        conn = _get_conn()
        _init_schema(conn)
        if action == 'get_all':
            return {'settings': _get_all_map(conn)}
        elif action == 'get_setting':
            key = inputs.get('key')
            row = conn.execute('SELECT value FROM settings WHERE key = ?', (key,)).fetchone()
            if row is None:
                return {'value': None}
            return {'value': row['value']}
        elif action == 'set_setting':
            key = inputs.get('key')
            value = inputs.get('value')
            with conn:
                conn.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (key, value))
            return {'key': key, 'value': value}
        elif action == 'ensure_defaults':
            with conn:
                conn.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', ('theme', 'system'))
                conn.execute('INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)', ('density', 'comfortable'))
            return {'settings': _get_all_map(conn)}
        elif action == 'set_many':
            settings = inputs.get('settings')
            with conn:
                for k, v in settings.items():
                    conn.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (k, v))
            return {'settings': _get_all_map(conn)}
        elif action == 'clear_all':
            with conn:
                cur = conn.execute('DELETE FROM settings')
                cleared = cur.rowcount if cur.rowcount is not None and cur.rowcount >= 0 else 0
            return {'cleared': int(cleared)}
        elif action == 'list_all':
            rows = conn.execute('SELECT key, value FROM settings ORDER BY key ASC').fetchall()
            items = [{'key': row['key'], 'value': row['value']} for row in rows]
            return {'items': items}
        else:
            return _error('unknown action: ' + str(action))
    except Exception as exc:
        return _error(str(exc))
    finally:
        if conn is not None:
            conn.close()
