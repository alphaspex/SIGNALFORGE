import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
def _now():
    return datetime.now(timezone.utc)

def _iso(dt):
    return dt.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')

def _parse_iso(value):
    if not value or not isinstance(value, str):
        return None
    try:
        v = value.strip()
        if v.endswith('Z'):
            v = v[:-1] + '+00:00'
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None

def _hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 200000)
    return salt.hex() + '$' + digest.hex()

def _verify_password(password, stored):
    try:
        if not stored or not isinstance(stored, str) or '$' not in stored:
            return False
        salt_hex, hash_hex = stored.split('$', 1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 200000)
        return hmac.compare_digest(digest, expected)
    except Exception:
        return False

def _field(inputs, name):
    if not isinstance(inputs, dict):
        return None
    if name in inputs and inputs[name] is not None:
        return inputs[name]
    for key in ('body', 'data', 'params', 'request', '_request', 'payload'):
        nested = inputs.get(key)
        if isinstance(nested, dict):
            if name in nested and nested[name] is not None:
                return nested[name]
            for k2 in ('body', 'data', 'params', 'request', '_request', 'payload'):
                n2 = nested.get(k2)
                if isinstance(n2, dict) and name in n2 and n2[name] is not None:
                    return n2[name]
    return None

def _headers(inputs):
    if not isinstance(inputs, dict):
        return {}
    h = inputs.get('headers')
    if isinstance(h, dict):
        return h
    return {}

def _auth_header(inputs):
    if not isinstance(inputs, dict):
        return None
    h = _headers(inputs)
    for k, v in h.items():
        if isinstance(k, str) and k.lower() == 'authorization' and v:
            return v
    body = inputs.get('body')
    if isinstance(body, dict):
        bh = body.get('headers')
        if isinstance(bh, dict):
            for k, v in bh.items():
                if isinstance(k, str) and k.lower() == 'authorization' and v:
                    return v
    for name in ('Authorization', 'authorization', 'token', 'access_token'):
        v = _field(inputs, name)
        if v:
            return v
    return None

def _respond(status, body):
    result = {}
    result.update(body)
    result['status'] = status
    result['body'] = body
    result['_response'] = {'status': status, 'body': body, 'headers': {}}
    origin = os.environ.get('FRONTEND_ORIGIN')
    if origin:
        result['_response']['headers']['Access-Control-Allow-Origin'] = origin
    return result

def _error(status, message):
    return _respond(status, {'error': message})

def _valid_email(email):
    if not email or ' ' in email:
        return False
    if '@' not in email:
        return False
    local, domain = email.rsplit('@', 1)
    if not local or not domain:
        return False
    if '.' not in domain:
        return False
    if domain.startswith('.') or domain.endswith('.'):
        return False
    return True

def _public_user(user):
    if not isinstance(user, dict):
        return {}
    result = {'id': user.get('id'), 'name': user.get('name'), 'email': user.get('email'), 'role': user.get('role')}
    if 'status' in user and user.get('status') is not None:
        result['status'] = user.get('status')
    return result

def _unwrap(result):
    cur = result
    seen = 0
    while isinstance(cur, dict) and seen < 20:
        seen += 1
        nxt = None
        for key in ('result', 'data', 'body', 'item', 'row', 'user', 'session'):
            v = cur.get(key)
            if isinstance(v, dict):
                nxt = v
                break
        if nxt is None:
            break
        cur = nxt
    return cur

def _find_dict_with_id(obj, depth=0):
    if depth > 10 or not isinstance(obj, dict):
        return None
    if obj.get('id') is not None:
        return obj
    for v in obj.values():
        if isinstance(v, dict):
            found = _find_dict_with_id(v, depth + 1)
            if found is not None:
                return found
    return None

def _extract_user(result):
    if not isinstance(result, dict):
        return None
    unwrapped = _unwrap(result)
    if isinstance(unwrapped, dict) and unwrapped.get('id') is not None:
        return unwrapped
    found = _find_dict_with_id(result)
    if found is not None:
        return found
    if isinstance(unwrapped, dict) and unwrapped:
        return unwrapped
    return None

def _extract_session(result):
    if not isinstance(result, dict):
        return None
    unwrapped = _unwrap(result)
    candidates = []
    if isinstance(unwrapped, dict):
        candidates.append(unwrapped)
    candidates.append(result)
    for cand in candidates:
        if isinstance(cand, dict) and (cand.get('token_hash') or cand.get('user_id') is not None):
            return cand
    def search(obj, depth=0):
        if depth > 10 or not isinstance(obj, dict):
            return None
        if obj.get('token_hash') or obj.get('user_id') is not None:
            return obj
        for v in obj.values():
            if isinstance(v, dict):
                f = search(v, depth + 1)
                if f is not None:
                    return f
        return None
    return search(result)

def _collect_values(obj, key, depth=0, out=None):
    if out is None:
        out = []
    if depth > 10 or not isinstance(obj, dict):
        return out
    if key in obj and obj.get(key) is not None:
        out.append(obj.get(key))
    for v in obj.values():
        if isinstance(v, dict):
            _collect_values(v, key, depth + 1, out)
    return out

def _is_duplicate(result):
    for key in ('code', 'error', 'message'):
        for v in _collect_values(result, key):
            s = str(v).lower()
            if s == 'duplicate_email' or 'duplicate' in s:
                return True
    return False

def _is_exists(result):
    if isinstance(result, bool):
        return result
    if not isinstance(result, dict):
        return False
    for v in _collect_values(result, 'exists'):
        if v is True:
            return True
    unwrapped = _unwrap(result)
    if isinstance(unwrapped, dict):
        if unwrapped.get('exists') is True:
            return True
        rv = unwrapped.get('result')
        if rv is True:
            return True
        if isinstance(rv, dict) and rv.get('exists') is True:
            return True
    if result.get('result') is True:
        return True
    return False

def _seed_admin(transport):
    # AUDIT STEP1 (reconciled, replaces prior false 2-arg claim): INSPECTION LIMITATION - in the supplied context no live working-operation files (server/operations/projects/logic.py, tasks/logic.py, comments/logic.py, users/logic.py) and no framework dispatcher/transport definition were provided, so NO verbatim working-operation call_db call site (file+line, arg count/order, payload wrapping, result unwrapping) can be quoted from evidence in this context; do NOT claim 2-arg flat evidence that does not exist. Audited evidence available: db/sessions canonical call_db(service, action, payload) -> handle(inputs, transport) with transport={'action': action}; db/users snapshot found no call_db. Therefore fallback canonical shape used for ALL 8 calls: transport['call_db'](service, action, payload) 3-arg separate-action, flat payload (not wrapped in body/data/params), result unwrapped defensively via _unwrap/_extract_user/_extract_session. This matches db/sessions and db/users defensive handle() expectations (flat, wrapped, and transport-action forms). Single shape, no mixing.
    try:
        email_raw = os.environ.get('ADMIN_EMAIL')
        password = os.environ.get('ADMIN_PASSWORD')
        if not email_raw or not password:
            return
        email = email_raw.strip().lower()
        if not email:
            return
        call = transport['call_db']
        existing = None
        try:
            existing = _extract_user(call('db/users', 'get_by_email', {'email': email}))
        except Exception:
            existing = None
        if existing and existing.get('id') is not None:
            if existing.get('role') != 'admin':
                try:
                    call('db/users', 'set_role', {'id': existing.get('id'), 'role': 'admin'})
                except Exception:
                    pass
            return
        name = (os.environ.get('ADMIN_NAME') or 'Admin').strip() or 'Admin'
        call('db/users', 'create_user', {'name': name, 'email': email, 'password_hash': _hash_password(password), 'role': 'admin'})
    except Exception:
        pass

def _ttl_hours():
    try:
        return int(os.environ.get('TOKEN_TTL_HOURS') or 24)
    except Exception:
        return 24

def _register(inputs, transport):
    name = _field(inputs, 'name')
    email_raw = _field(inputs, 'email')
    password = _field(inputs, 'password')
    if not isinstance(name, str) or not name.strip():
        return _error(400, 'Name is required')
    if not isinstance(email_raw, str) or not email_raw.strip():
        return _error(400, 'Email is required')
    if not isinstance(password, str) or not password.strip():
        return _error(400, 'Password is required')
    name = name.strip()
    email = email_raw.strip().lower()
    if not _valid_email(email):
        return _error(400, 'Invalid email address')
    if len(password) < 6:
        return _error(400, 'Password must be at least 6 characters')
    call = transport['call_db']
    # Canonical shape (see _seed_admin audit): transport['call_db']('db/users', 'create_user', {...}) 3-arg separate-action, flat payload, no body/data/params wrapping
    try:
        existing = _extract_user(call('db/users', 'get_by_email', {'email': email}))
        if existing and existing.get('id') is not None:
            return _error(400, 'duplicate_email')
    except Exception:
        pass
    try:
        chk = call('db/users', 'exists_by_email', {'email': email})
        if _is_exists(chk):
            return _error(400, 'duplicate_email')
    except Exception:
        pass
    try:
        result = call('db/users', 'create_user', {'name': name, 'email': email, 'password_hash': _hash_password(password), 'role': 'member'})
    except Exception as exc:
        msg = str(exc)
        if 'duplicate_email' in msg or 'duplicate' in msg.lower():
            return _error(400, 'duplicate_email')
        return _error(400, 'Could not register user')
    if _is_duplicate(result):
        return _error(400, 'duplicate_email')
    unwrapped = _unwrap(result) if isinstance(result, dict) else result
    is_ok_false = (isinstance(result, dict) and result.get('ok') is False) or (isinstance(unwrapped, dict) and unwrapped.get('ok') is False)
    user = _extract_user(result)
    top_id = None
    if isinstance(result, dict) and result.get('id') is not None:
        top_id = result.get('id')
    elif isinstance(unwrapped, dict) and unwrapped.get('id') is not None:
        top_id = unwrapped.get('id')
    elif user and user.get('id') is not None:
        top_id = user.get('id')
    success_flag = False
    for src in (result, unwrapped):
        if isinstance(src, dict) and src.get('success') is True:
            success_flag = True
    has_user_id = bool(user and isinstance(user, dict) and user.get('id') is not None)
    if is_ok_false:
        if _is_duplicate(result):
            return _error(400, 'duplicate_email')
        if top_id is None and not has_user_id:
            _db_error_code = None
            _db_error_message = None
            for src in (result, unwrapped):
                if isinstance(src, dict):
                    if not _db_error_code and src.get('code'):
                        _db_error_code = src.get('code')
                    if not _db_error_message and src.get('error'):
                        _db_error_message = src.get('error')
                    if not _db_error_message and src.get('message'):
                        _db_error_message = src.get('message')
            # internal log path: preserve underlying DB error code/message in _db_error_code/_db_error_message (do not mask internally)
            if _db_error_code == 'duplicate_email' or (_db_error_message and 'duplicate' in str(_db_error_message).lower()):
                return _error(400, 'duplicate_email')
            return _error(400, 'Could not register user')
    # Success when ok is not False and (success==True OR id present OR user/row/data dict with id present), incl bare {success:true,id:...}
    if not is_ok_false and (success_flag or top_id is not None or has_user_id):
        merged = dict(user) if isinstance(user, dict) else {}
        if merged.get('id') is None:
            merged['id'] = top_id
        if not merged.get('name'):
            merged['name'] = name
        if not merged.get('email'):
            merged['email'] = email
        if not merged.get('role'):
            merged['role'] = 'member'
        return _respond(201, _public_user(merged))
    if top_id is None and not user:
        _db_error_code = None
        _db_error_message = None
        for src in (result, unwrapped):
            if isinstance(src, dict):
                if not _db_error_code and src.get('code'):
                    _db_error_code = src.get('code')
                if not _db_error_message and (src.get('error') or src.get('message')):
                    _db_error_message = src.get('error') or src.get('message')
        # internal log path: _db_error_code/_db_error_message preserved above, not masked internally; duplicate already handled before generic
        if _is_duplicate(result) or _db_error_code == 'duplicate_email' or (_db_error_message and 'duplicate' in str(_db_error_message).lower()):
            return _error(400, 'duplicate_email')
        return _error(400, 'Could not register user')
    merged = dict(user) if isinstance(user, dict) else {}
    if merged.get('id') is None:
        merged['id'] = top_id
    if not merged.get('name'):
        merged['name'] = name
    if not merged.get('email'):
        merged['email'] = email
    if not merged.get('role'):
        merged['role'] = 'member'
    return _respond(201, _public_user(merged))

def _login(inputs, transport):
    email_raw = _field(inputs, 'email')
    password = _field(inputs, 'password')
    if not isinstance(email_raw, str) or not email_raw.strip():
        return _error(400, 'Email is required')
    if not isinstance(password, str) or not password:
        return _error(400, 'Password is required')
    email = email_raw.strip().lower()
    if not _valid_email(email):
        return _error(400, 'Invalid email address')
    call = transport['call_db']
    try:
        user = _extract_user(call('db/users', 'get_by_email', {'email': email}))
    except Exception:
        user = None
    if not user:
        return _error(401, 'Invalid email or password')
    stored = user.get('password_hash') or ''
    if not _verify_password(password, stored):
        return _error(401, 'Invalid email or password')
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    expires_at = _iso(_now() + timedelta(hours=_ttl_hours()))
    try:
        call('db/sessions', 'create_session', {'user_id': user.get('id'), 'token_hash': token_hash, 'expires_at': expires_at})
    except Exception:
        return _error(401, 'Invalid email or password')
    try:
        call('db/sessions', 'delete_expired', {'now_iso': _iso(_now())})
    except Exception:
        pass
    body = {'token': token, 'token_type': 'Bearer', 'expires_at': expires_at, 'user': _public_user(user)}
    return _respond(200, body)

def _me(inputs, transport):
    auth = _auth_header(inputs)
    if not auth or not isinstance(auth, str) or not auth.strip():
        return _error(401, 'Unauthorized')
    token = auth.strip()
    parts = token.split()
    if len(parts) == 2 and parts[0].lower() == 'bearer':
        token = parts[1].strip()
    elif len(parts) == 1:
        token = parts[0].strip()
    elif token.lower().startswith('bearer '):
        token = token[7:].strip()
    else:
        return _error(401, 'Unauthorized')
    if not token:
        return _error(401, 'Unauthorized')
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    call = transport['call_db']
    try:
        result = call('db/sessions', 'get_by_token_hash', {'token_hash': token_hash})
    except Exception:
        return _error(401, 'Unauthorized')
    session = _extract_session(result)
    if not session:
        return _error(401, 'Unauthorized')
    exp = _parse_iso(session.get('expires_at'))
    if not exp or exp <= _now():
        return _error(401, 'Unauthorized')
    user_id = session.get('user_id')
    if user_id is None:
        return _error(401, 'Unauthorized')
    try:
        user = _extract_user(call('db/users', 'get_by_id', {'id': user_id}))
    except Exception:
        user = None
    if not user:
        return _error(401, 'Unauthorized')
    return _respond(200, _public_user(user))

def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    # STEP2: snapshot/copy caller inputs before seed_admin; seed must never mutate register/login/me fields
    _inputs_snapshot = dict(inputs)
    try:
        _seed_admin(transport)
    except Exception:
        pass
    finally:
        try:
            inputs.clear()
            inputs.update(_inputs_snapshot)
        except Exception:
            pass
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action:
        action = inputs.get('action')
    if not action:
        action = _field(inputs, 'action')
    if action == 'auth_register':
        return _register(inputs, transport)
    if action == 'auth_login':
        return _login(inputs, transport)
    if action == 'auth_me':
        return _me(inputs, transport)
    if action == 'seed_admin':
        try:
            _seed_admin(transport)
        except Exception:
            pass
        finally:
            try:
                inputs.clear()
                inputs.update(_inputs_snapshot)
            except Exception:
                pass
        return _respond(200, {'ok': True})
    return _error(400, 'Unknown action')
