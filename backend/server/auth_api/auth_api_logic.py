import os
import json
import datetime
import uuid

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'email': 'string?', 'password': 'string?', 'confirm_password': 'string?', 'role': 'string?', 'google_id': 'string?', 'reset_token': 'string?', 'action': 'string?'})
    ctx.outputs({'user': 'dict?', 'token': 'string?', 'error': 'string?', 'success': 'boolean?'})
    ctx.uses('os')
    ctx.uses('json')
    ctx.uses('datetime')
    ctx.uses('uuid')
# <<< declare_contract

# >>> handle
def handle(inputs):
    action = inputs.get('action')
    email = inputs.get('email')
    password = inputs.get('password')
    confirm_password = inputs.get('confirm_password')
    role = inputs.get('role')
    google_id = inputs.get('google_id')
    reset_token = inputs.get('reset_token')
    if confirm_password is not None and password is not None and confirm_password != password:
        return {'error': 'passwords do not match'}
    db_path = os.environ.get('AUTH_DB_PATH', 'auth_db.json')
    secret = os.environ.get('AUTH_SECRET', 'dev-secret-change-me')
    def load_db():
        try:
            with open(db_path, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {'users': []}
    def save_db(db):
        tmp_path = db_path + '.tmp'
        with open(tmp_path, 'w') as f:
            json.dump(db, f, indent=2)
        os.replace(tmp_path, db_path)
    def hash_password(pw):
        s = pw + secret
        h1 = 2166136261
        h2 = 5381
        for ch in s:
            c = ord(ch)
            h1 = ((h1 ^ c) * 16777619) & 0xFFFFFFFF
            h2 = ((h2 * 33) ^ c) & 0xFFFFFFFF
        return format(h1, '08x') + format(h2, '08x') + ':' + str(len(s))
    def make_token(user_id):
        payload = {'sub': str(user_id), 'iat': int(datetime.datetime.utcnow().timestamp())}
        return str(uuid.uuid4()) + ':' + json.dumps(payload)
    def find_user_by_email(db, email):
        for u in db['users']:
            if u.get('email') == email:
                return u
        return None
    def find_user_by_google(db, google_id):
        for u in db['users']:
            if u.get('google_id') == google_id:
                return u
        return None
    def public_user(u):
        return {'id': u['id'], 'email': u['email'], 'role': u.get('role', 'customer'), 'created_at': u.get('created_at')}
    db = load_db()
    if action == 'signup':
        if not email or not password:
            return {'error': 'email and password are required'}
        if find_user_by_email(db, email):
            return {'error': 'email already registered'}
        user_id = str(uuid.uuid4())
        user = {'id': user_id, 'email': email, 'password_hash': hash_password(password), 'role': role or 'customer', 'google_id': None, 'created_at': datetime.datetime.utcnow().isoformat(), 'updated_at': datetime.datetime.utcnow().isoformat()}
        db['users'].append(user)
        save_db(db)
        return {'user': public_user(user), 'token': make_token(user_id)}
    elif action == 'login':
        if not email or not password:
            return {'error': 'email and password are required'}
        user = find_user_by_email(db, email)
        if not user or user.get('password_hash') != hash_password(password):
            return {'error': 'invalid email or password'}
        return {'user': public_user(user), 'token': make_token(user['id'])}
    elif action == 'google':
        if not google_id:
            return {'error': 'google_id is required'}
        user = find_user_by_google(db, google_id)
        if not user and email:
            user = find_user_by_email(db, email)
            if user:
                user['google_id'] = google_id
                user['updated_at'] = datetime.datetime.utcnow().isoformat()
                save_db(db)
        if not user:
            user_id = str(uuid.uuid4())
            user = {'id': user_id, 'email': email, 'password_hash': None, 'role': role or 'customer', 'google_id': google_id, 'created_at': datetime.datetime.utcnow().isoformat(), 'updated_at': datetime.datetime.utcnow().isoformat()}
            db['users'].append(user)
            save_db(db)
        return {'user': public_user(user), 'token': make_token(user['id'])}
    elif action == 'forgot-password':
        if not email:
            return {'error': 'email is required'}
        user = find_user_by_email(db, email)
        if not user:
            return {'success': True}
        token = str(uuid.uuid4())
        user['reset_token'] = token
        user['reset_token_expires'] = (datetime.datetime.utcnow() + datetime.timedelta(hours=1)).isoformat()
        save_db(db)
        return {'success': True, 'token': token}
    elif action == 'me':
        token = inputs.get('token')
        if not token:
            return {'error': 'token is required'}
        parts = token.split(':', 1)
        if len(parts) != 2:
            return {'error': 'invalid token'}
        try:
            payload = json.loads(parts[1])
        except (json.JSONDecodeError, IndexError):
            return {'error': 'invalid token'}
        user = None
        for u in db['users']:
            if str(u['id']) == str(payload.get('sub')):
                user = u
                break
        if not user:
            return {'error': 'user not found'}
        return {'user': public_user(user)}
    elif action == 'logout':
        return {'success': True}
    return {'error': 'unknown action'}
# <<< handle
