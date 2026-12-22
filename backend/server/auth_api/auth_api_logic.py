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

# >>> apply_inferred_action
def apply_inferred_action(inputs, transport=None):
    _MAP = {'signup': 'signup', 'register': 'signup', 'auth_signup': 'signup', 'login': 'login', 'signin': 'login', 'sign-in': 'login', 'auth_login': 'login', 'google': 'google', 'google-auth': 'google', 'auth_google': 'google', 'forgot_password': 'forgot', 'forgot-password': 'forgot', 'forgot': 'forgot', 'forgotpassword': 'forgot', 'forgot_password_request': 'forgot', 'reset-password': 'forgot', 'reset_password': 'forgot', 'auth_forgot_password': 'forgot', 'auth_forgot-password': 'forgot', 'auth_forgot': 'forgot', 'me': 'me', 'auth_me': 'me', 'current-user': 'me', 'current_user': 'me', 'profile': 'me', 'logout': 'logout', 'signout': 'logout', 'sign-out': 'logout', 'auth_logout': 'logout'}
    def _norm(v):
        if not isinstance(v, str):
            return None
        s = v.strip().lower()
        if not s:
            return None
        s = s.split('?')[0].strip().strip('/')
        if '/' in s:
            parts = [p for p in s.split('/') if p]
            s = parts[-1] if parts else s
        s = s.split('.')[0].strip()
        if s in _MAP:
            return _MAP[s]
        if s.startswith('auth_'):
            rest = s[5:]
            if rest in _MAP:
                return _MAP[rest]
        return _MAP.get(s)
    def _cands(obj):
        out = []
        if isinstance(obj, dict):
            for k in ('action', '_action', 'route', '_route', 'route_id', '_route_id', 'endpoint', '_endpoint', 'path', '_path', 'url', '_url', 'request_path', '_request_path', 'operation', '_operation', 'intent', '_intent', 'action_hint', '_action_hint', 'route_identifier', '_route_identifier', '_transport_path', 'transport_path'):
                if obj.get(k):
                    out.append(obj.get(k))
            for k in ('params', 'query', 'headers'):
                sub = obj.get(k)
                if isinstance(sub, dict):
                    for kk in ('action', 'route', 'path', 'endpoint', '_route', 'route_id', '_route_id'):
                        if sub.get(kk):
                            out.append(sub.get(kk))
        elif obj is not None:
            for attr in ('path', 'route', 'endpoint', 'url', 'action', 'route_id'):
                try:
                    v = getattr(obj, attr, None)
                except Exception:
                    v = None
                if v:
                    out.append(v)
        return out
    if not isinstance(inputs, dict):
        inputs = {}
    a = _norm(inputs.get('action'))
    if a:
        return a
    for cand in _cands(inputs) + _cands(transport) + _cands(inputs.get('_transport')) + _cands(inputs.get('transport')):
        a = _norm(cand) if isinstance(cand, str) else None
        if a:
            return a
    email = inputs.get('email')
    password = inputs.get('password')
    role = inputs.get('role')
    if inputs.get('token'):
        return 'me'
    if inputs.get('google_id'):
        return 'google'
    if inputs.get('reset_token'):
        return 'forgot'
    if email and password and role:
        return 'signup'
    if email and password:
        return 'login'
    if email:
        return 'forgot'
    return None
# <<< apply_inferred_action

# >>> shape_auth_response
def shape_auth_response(result):
    if not isinstance(result, dict):
        return {'success': False, 'error': 'invalid response'}
    out = dict(result)
    for k in ('password', 'confirm_password', 'password_hash', 'reset_token', 'reset_token_expires'):
        out.pop(k, None)
    u = out.get('user')
    if isinstance(u, dict):
        cu = dict(u)
        for k in ('password', 'confirm_password', 'password_hash', 'reset_token', 'reset_token_expires', 'google_id'):
            cu.pop(k, None)
        out['user'] = cu
    return out
# <<< shape_auth_response

# >>> handle
def handle(inputs, transport=None):
    if not isinstance(inputs, dict):
        inputs = {}
    def _clean(v):
        return v.strip() if isinstance(v, str) else v
    email = _clean(inputs.get('email'))
    if isinstance(email, str):
        email = email.strip().lower() or None
    password = inputs.get('password')
    confirm_password = inputs.get('confirm_password')
    role = _clean(inputs.get('role'))
    google_id = _clean(inputs.get('google_id'))
    reset_token = _clean(inputs.get('reset_token'))
    if password and confirm_password and confirm_password != password:
        return shape_auth_response({'success': False, 'error': 'passwords do not match'})
    action = apply_inferred_action(inputs, transport)
    db_path = os.environ.get('AUTH_DB_PATH', 'auth_db.json')
    secret = os.environ.get('AUTH_SECRET', 'dev-secret-change-me')
    def load_db():
        try:
            with open(db_path, 'r') as f:
                data = json.load(f)
            if not isinstance(data, dict) or not isinstance(data.get('users'), list):
                return {'users': []}
            return data
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {'users': []}
    def save_db(db):
        tmp_path = db_path + '.tmp.' + str(uuid.uuid4())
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
    def find_by_email(db, em):
        for u in db['users']:
            if isinstance(u, dict) and isinstance(u.get('email'), str) and u.get('email').strip().lower() == em:
                return u
        return None
    def find_by_google(db, gid):
        for u in db['users']:
            if isinstance(u, dict) and u.get('google_id') == gid:
                return u
        return None
    def public_user(u):
        return {'id': u.get('id'), 'email': u.get('email'), 'role': u.get('role', 'customer'), 'created_at': u.get('created_at')}
    def unauthorized():
        body = json.dumps({'success': False, 'error': 'unauthorized'})
        return shape_auth_response({'success': False, 'error': 'unauthorized', '_response': {'status': 401, 'headers': {'Content-Type': 'application/json'}, 'body_bytes': body.encode('utf-8'), 'content_type': 'application/json'}})
    db = load_db()
    if action == 'signup':
        if not email or not password:
            return shape_auth_response({'success': False, 'error': 'email and password are required'})
        if find_by_email(db, email):
            return shape_auth_response({'success': False, 'error': 'email already registered'})
        user_id = str(uuid.uuid4())
        now = datetime.datetime.utcnow().isoformat()
        user = {'id': user_id, 'email': email, 'password_hash': hash_password(password), 'role': role or 'customer', 'google_id': None, 'created_at': now, 'updated_at': now}
        db['users'].append(user)
        save_db(db)
        return shape_auth_response({'success': True, 'user': public_user(user), 'token': make_token(user_id)})
    elif action == 'login':
        if not email or not password:
            return shape_auth_response({'success': False, 'error': 'email and password are required'})
        user = find_by_email(db, email)
        if not user or not user.get('password_hash') or user.get('password_hash') != hash_password(password):
            return shape_auth_response({'success': False, 'error': 'invalid email or password'})
        return shape_auth_response({'success': True, 'user': public_user(user), 'token': make_token(user['id'])})
    elif action == 'google':
        if not google_id and not email:
            return shape_auth_response({'success': False, 'error': 'google_id is required'})
        user = find_by_google(db, google_id) if google_id else None
        if not user and email:
            user = find_by_email(db, email)
            if user and google_id and not user.get('google_id'):
                user['google_id'] = google_id
                user['updated_at'] = datetime.datetime.utcnow().isoformat()
                save_db(db)
        if not user:
            user_id = str(uuid.uuid4())
            now = datetime.datetime.utcnow().isoformat()
            user = {'id': user_id, 'email': email, 'password_hash': None, 'role': role or 'customer', 'google_id': google_id, 'created_at': now, 'updated_at': now}
            db['users'].append(user)
            save_db(db)
        return shape_auth_response({'success': True, 'user': public_user(user), 'token': make_token(user['id'])})
    elif action == 'forgot':
        if not email and not reset_token:
            return shape_auth_response({'success': False, 'error': 'email is required'})
        if not email:
            return shape_auth_response({'success': True})
        user = find_by_email(db, email)
        if user:
            user['reset_token'] = str(uuid.uuid4())
            user['reset_token_expires'] = (datetime.datetime.utcnow() + datetime.timedelta(hours=1)).isoformat()
            save_db(db)
        return shape_auth_response({'success': True})
    elif action == 'me':
        token = inputs.get('token')
        if not token and isinstance(transport, dict):
            token = transport.get('token')
            hdrs = transport.get('headers') or {}
            if isinstance(hdrs, dict):
                for hk, hv in hdrs.items():
                    if isinstance(hk, str) and hk.lower() == 'authorization' and isinstance(hv, str) and hv.lower().startswith('bearer '):
                        token = hv[7:].strip()
                        break
        if not token:
            return unauthorized()
        parts = str(token).split(':', 1)
        if len(parts) != 2:
            return unauthorized()
        try:
            payload = json.loads(parts[1])
        except (json.JSONDecodeError, IndexError, TypeError):
            return unauthorized()
        if not isinstance(payload, dict) or not payload.get('sub'):
            return unauthorized()
        user = None
        for u in db['users']:
            if isinstance(u, dict) and str(u.get('id')) == str(payload.get('sub')):
                user = u
                break
        if not user:
            return unauthorized()
        return shape_auth_response({'success': True, 'user': public_user(user)})
    elif action == 'logout':
        return shape_auth_response({'success': True})
    return shape_auth_response({'success': False, 'error': 'unknown action'})
# <<< handle
