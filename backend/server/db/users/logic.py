import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone

_LOCK = threading.Lock()


def _path():
    return os.environ.get('DATA_FILE_PATH', './data/clipvault.json')


def _now():
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')


def _hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
    return f"pbkdf2_sha256$100000${salt.hex()}${digest.hex()}"


def _demo_user():
    return {
        'id': uuid.uuid4().hex,
        'email': 'demo@clipvault.dev',
        'name': 'Demo User',
        'password_hash': _hash_password('demo1234'),
        'created_at': _now(),
    }


def _empty():
    return {'users': [], 'snippets': [], 'collections': []}


def _load():
    path = _path()
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        data = _empty()
        data['users'] = [_demo_user()]
        _save(data)
        return data
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        data = _empty()
        data['users'] = [_demo_user()]
        _save(data)
        return data
    if not isinstance(data, dict):
        data = _empty()
    for key in ('users', 'snippets', 'collections'):
        if not isinstance(data.get(key), list):
            data[key] = []
    return data


def _save(data):
    path = _path()
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = inputs.get('action') or transport.get('action')
    with _LOCK:
        data = _load()
        users = data['users']
        if action == 'create_user':
            user = {
                'id': uuid.uuid4().hex,
                'email': str(inputs.get('email', '')).strip(),
                'name': str(inputs.get('name', '')).strip(),
                'password_hash': str(inputs.get('password_hash', '')),
                'created_at': _now(),
            }
            users.append(user)
            _save(data)
            return {'user': dict(user)}
        if action == 'get_user_by_email':
            email = str(inputs.get('email', '')).strip().lower()
            for u in users:
                if str(u.get('email', '')).strip().lower() == email:
                    return {'user': dict(u)}
            return {'user': None}
        if action == 'get_user_by_id':
            uid = str(inputs.get('id', ''))
            for u in users:
                if str(u.get('id', '')) == uid:
                    return {'user': dict(u)}
            return {'user': None}
        if action == 'list_users':
            safe = [{k: v for k, v in u.items() if k != 'password_hash'} for u in users]
            return {'users': safe}
    return {'error': f'unknown action: {action}'}
