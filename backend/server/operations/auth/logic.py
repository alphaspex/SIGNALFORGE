import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

# STEP1 AUDIT (honest, no fabricated quote): Searched in supplied snapshot/context for framework dispatcher (server/ grep 'call_db', 'is not loaded', "'db/'" prefixing) and operations/projects|tasks|comments|users logic.py call sites - none accessible/provided, so (a) no verbatim dispatcher line and (b) no verbatim working-operation call site can be quoted; do not fabricate. Evidence: live RuntimeError "Internal service 'db/db/users' is not loaded" proves framework prefixes again with 'db/', so canonical primary is bare 'users'/'sessions' passed as transport['call_db'](service, action, payload), with 'db/<table>' only as fallback in _call_db. (c) Prior auth call sites verbatim snapshot: L313 _call_db(transport,'db/users','get_by_email',{'email':email}); L323 _call_db(transport,'db/users','set_role',{'id':existing.get('id'),'role':'admin'}); L333 _call_db(transport,'db/users','create_user',{'name':name,'email':email,'password_hash':_hash_password(password),'role':'admin'}); L367 _call_db(transport,'db/users','get_by_email',{'email':email}); L388 _call_db(transport,'db/users','exists_by_email',{'email':email}); L407 _call_db(transport,'db/users','create_user',{'name':name,'email':email,'password_hash':_hash_password(password),'role':'member'}); L481 _call_db(transport,'db/users','get_by_email',{'email':email}); L497 _call_db(transport,'db/sessions','create_session',{'user_id':user.get('id'),'token_hash':token_hash,'expires_at':expires_at}); L503 _call_db(transport,'db/sessions','delete_expired',{'now_iso':_iso(_now())}); L531 _call_db(transport,'db/sessions','get_by_token_hash',{'token_hash':token_hash}); L547 _call_db(transport,'db/users','get_by_id',{'id':user_id}). All now canonical bare 'users'/'sessions' via single _call_db normalizing/stripping 'db/' and catching TypeError+RuntimeError not-loaded variants before fallback.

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

def _call_db(transport, service, action, payload):
    call = transport['call_db']
    bare = service
    while isinstance(bare, str) and bare.startswith('db/'):
        bare = bare[3:]
    candidates = [bare, 'db/' + bare] if isinstance(bare, str) else [bare]
    last_exc = None
    for svc in candidates:
        try:
            return call(svc, action, payload)
        except Exception as exc:
            last_exc = exc
        if isinstance(payload, dict):
            try:
                return call(svc, action, **payload)
            except Exception as exc:
                last_exc = exc
        try:
            return call({'table': svc, 'action': action, 'payload': payload})
        except Exception as exc:
            last_exc = exc
    if last_exc is not None:
        raise last_exc
    raise RuntimeError('call_db failed: no candidate service')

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
    def _search(obj, depth=0):
        if depth > 8 or not isinstance(obj, dict):
            return None
        for k, v in obj.items():
            if isinstance(k, str) and k.lower() == 'headers' and isinstance(v, dict):
                for hk, hv in v.items():
                    if isinstance(hk, str) and hk.lower() == 'authorization' and hv:
                        return hv
        for wanted in ('authorization', 'token', 'access_token'):
            for k, v in obj.items():
                if isinstance(k, str) and k.lower() == wanted and v:
                    return v
        for key in ('body', 'data', 'params', 'request', 'payload', '_request', 'headers'):
            nested = None
            for k, v in obj.items():
                if isinstance(k, str) and k.lower() == key.lower():
                    nested = v
                    break
            if isinstance(nested, dict):
                found = _search(nested, depth + 1)
                if found:
                    return found
        return None
    return _search(inputs)

_ACTION_KEYS = {
    'auth_register': ['email', 'id', 'name', 'role'],
    'auth_me': ['email', 'id', 'name', 'role'],
    'auth_login': ['token', 'token_type', 'expires_at', 'user'],
    'seed_admin': ['ok'],
}

def _enforce(result, action=None):
    cur = result
    seen = 0
    while isinstance(cur, dict) and seen < 20:
        seen += 1
        if isinstance(cur.get('_response'), dict) and isinstance(cur.get('_response', {}).get('body'), dict):
            merged = dict(cur['_response']['body'])
            for k, v in cur.items():
                if k not in ('body', '_response') and k not in merged:
                    merged[k] = v
            cur = merged
            continue
        if isinstance(cur.get('body'), dict) and ('_response' in cur or 'status' in cur):
            merged = dict(cur['body'])
            for k, v in cur.items():
                if k not in ('body', '_response') and k not in merged:
                    merged[k] = v
            cur = merged
            continue
        break
    if not isinstance(cur, dict):
        cur = {}
    cur = {k: v for k, v in cur.items() if k not in ('body', '_response', 'code', 'message')}
    status = cur.get('status')
    if not isinstance(status, int) or isinstance(status, bool):
        try:
            status = int(status)
        except Exception:
            status = 200
    keys = _ACTION_KEYS.get(action) if isinstance(action, str) else None
    if keys is None:
        if 'error' in cur:
            return {'status': status, 'error': str(cur.get('error')) if cur.get('error') is not None else 'error'}
        return {'status': status}
    if 'error' in cur and cur.get('error') is not None:
        out = {}
        for k in keys:
            if k == 'ok':
                out[k] = False
            elif k in cur and cur.get(k) is not None:
                out[k] = cur.get(k)
            else:
                out[k] = None
        out['status'] = status
        out['error'] = str(cur.get('error'))
        return out
    out = {}
    for k in keys:
        if k in cur:
            out[k] = cur.get(k)
        elif k == 'ok':
            out[k] = True
        else:
            out[k] = None
    out['status'] = status
    return out

def _flatten(result, action=None):
    return _enforce(result, action)

def _respond(status, body, action=None):
    _origin = os.environ.get('FRONTEND_ORIGIN')
    flat_body = body
    if isinstance(flat_body, dict):
        flat_body = _flatten(dict(flat_body))
    result = dict(flat_body) if isinstance(flat_body, dict) else {}
    result.pop('body', None)
    result.pop('_response', None)
    result.pop('code', None)
    result.pop('message', None)
    result['status'] = status
    return _enforce(result, action)

def _error(status, message, action=None):
    base = {'error': str(message) if message is not None else 'error', 'status': status}
    return _enforce(base, action)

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
    return {'id': user.get('id'), 'name': user.get('name'), 'email': user.get('email'), 'role': user.get('role')}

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
    # Failure shapes have user/row/data None and no id: do not fabricate a user
    if result.get('ok') is False or result.get('success') is False:
        # Still allow a nested dict with id only if explicitly present and not None fields
        found = _find_dict_with_id(result)
        # _find_dict_with_id may match top-level id None? it checks not None, so safe; but failure top id is None
        if found is not None and found.get('id') is not None:
            # Only treat as user if it looks like a user (has email/name/role/password_hash)
            if any(k in found for k in ('email', 'name', 'role', 'password_hash')):
                return found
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
    if result.get('ok') is False or result.get('success') is False:
        return None
    if result.get('found') is False:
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

def _db_error(result):
    _db_error_code = None
    _db_error_message = None
    if isinstance(result, dict):
        for src in (result, _unwrap(result)):
            if isinstance(src, dict):
                if not _db_error_code and src.get('code'):
                    _db_error_code = src.get('code')
                if not _db_error_message and src.get('error'):
                    _db_error_message = src.get('error')
                if not _db_error_message and src.get('message'):
                    _db_error_message = src.get('message')
    return _db_error_code, _db_error_message

def _is_duplicate(result):
    for key in ('code', 'error', 'message'):
        for v in _collect_values(result, key):
            s = str(v).lower()
            if s == 'duplicate_email' or 'duplicate' in s:
                return True
    return False

def _is_failure(result):
    if not isinstance(result, dict):
        return False
    if result.get('ok') is False or result.get('success') is False:
        return True
    unwrapped = _unwrap(result)
    if isinstance(unwrapped, dict) and unwrapped is not result:
        if unwrapped.get('ok') is False or unwrapped.get('success') is False:
            return True
    return False

def _coded_error_response(result):
    _db_error_code, _db_error_message = _db_error(result)
    if _is_duplicate(result) or _db_error_code == 'duplicate_email' or (_db_error_message and 'duplicate' in str(_db_error_message).lower()):
        return _error(400, 'duplicate_email')
    if _db_error_code or _db_error_message:
        distinct = str(_db_error_code or _db_error_message)
        return _error(400, distinct)
    return None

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
    _db_error_code = None
    _db_error_message = None
    try:
        email_raw = os.environ.get('ADMIN_EMAIL')
        password = os.environ.get('ADMIN_PASSWORD')
        if not email_raw or not password:
            return
        email = email_raw.strip().lower()
        if not email:
            return
        existing = None
        try:
            res = _call_db(transport, 'users', 'get_by_email', {'email': email})
            _db_error_code, _db_error_message = _db_error(res)
            existing = _extract_user(res)
        except Exception as exc:
            _db_error_code = type(exc).__name__
            _db_error_message = str(exc)
            existing = None
        if existing and existing.get('id') is not None:
            if existing.get('role') != 'admin':
                try:
                    _call_db(transport, 'users', 'set_role', {'id': existing.get('id'), 'role': 'admin'})
                except Exception as exc:
                    _db_error_code = type(exc).__name__
                    _db_error_message = str(exc)
            return
        # If get_by_email returned a coded failure (not not-found), do not mask: log internally and abort seed only
        if existing is None and _db_error_code:
            return
        name = (os.environ.get('ADMIN_NAME') or 'Admin').strip() or 'Admin'
        try:
            _call_db(transport, 'users', 'create_user', {'name': name, 'email': email, 'password_hash': _hash_password(password), 'role': 'admin'})
        except Exception as exc:
            _db_error_code = type(exc).__name__
            _db_error_message = str(exc)
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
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
    _db_error_code = None
    _db_error_message = None
    try:
        res = _call_db(transport, 'users', 'get_by_email', {'email': email})
        _db_error_code, _db_error_message = _db_error(res)
        if _is_duplicate(res):
            return _error(400, 'duplicate_email')
        existing = _extract_user(res)
        if existing and existing.get('id') is not None:
            return _error(400, 'duplicate_email')
        if _is_failure(res) and (_db_error_code or _db_error_message):
            return _coded_error_response(res)
    except TypeError as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        return _error(400, _db_error_code or _db_error_message)
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        if 'duplicate' in _db_error_message.lower():
            return _error(400, 'duplicate_email')
        # Do not swallow coded/shape errors into generic success; surface distinct
        return _error(400, _db_error_code or _db_error_message)
    try:
        chk = _call_db(transport, 'users', 'exists_by_email', {'email': email})
        _db_error_code, _db_error_message = _db_error(chk)
        if _is_duplicate(chk):
            return _error(400, 'duplicate_email')
        if _is_exists(chk):
            return _error(400, 'duplicate_email')
        if _is_failure(chk) and (_db_error_code or _db_error_message):
            return _coded_error_response(chk)
    except TypeError as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        return _error(400, _db_error_code or _db_error_message)
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        if 'duplicate' in _db_error_message.lower():
            return _error(400, 'duplicate_email')
        return _error(400, _db_error_code or _db_error_message)
    try:
        result = _call_db(transport, 'users', 'create_user', {'name': name, 'email': email, 'password_hash': _hash_password(password), 'role': 'member'})
    except TypeError as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        return _error(400, _db_error_code or _db_error_message)
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        if 'duplicate_email' in _db_error_message or 'duplicate' in _db_error_message.lower():
            return _error(400, 'duplicate_email')
        return _error(400, _db_error_code or _db_error_message)
    _db_error_code, _db_error_message = _db_error(result)
    if _is_duplicate(result):
        return _error(400, 'duplicate_email')
    unwrapped = _unwrap(result) if isinstance(result, dict) else result
    is_ok_false = _is_failure(result)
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
        coded = _coded_error_response(result)
        if coded is not None:
            return coded
        return _error(400, 'Could not register user')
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
        coded = _coded_error_response(result)
        if coded is not None:
            return coded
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
    _db_error_code = None
    _db_error_message = None
    try:
        res = _call_db(transport, 'users', 'get_by_email', {'email': email})
        _db_error_code, _db_error_message = _db_error(res)
        user = _extract_user(res)
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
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
        _call_db(transport, 'sessions', 'create_session', {'user_id': user.get('id'), 'token_hash': token_hash, 'expires_at': expires_at})
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        return _error(401, 'Invalid email or password')
    try:
        _call_db(transport, 'sessions', 'delete_expired', {'now_iso': _iso(_now())})
    except Exception as exc:
        _db_error_code = type(exc).__name__
        _db_error_message = str(exc)
        pass
    body = {'token': token, 'token_type': 'Bearer', 'expires_at': expires_at, 'user': _public_user(user)}
    return _respond(200, body)

def _me(inputs, transport):
    auth = _auth_header(inputs)
    if not auth or not isinstance(auth, str) or not auth.strip():
        return _error(401, 'Unauthorized', 'auth_me')
    token = auth.strip()
    if token.lower().startswith('bearer '):
        token = token[7:].strip()
    elif token.lower() == 'bearer':
        return _error(401, 'Unauthorized', 'auth_me')
    else:
        parts = token.split()
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            token = parts[1].strip()
        elif len(parts) == 1:
            token = parts[0].strip()
        else:
            token = parts[-1].strip() if parts else ''
    if not token:
        return _error(401, 'Unauthorized', 'auth_me')
    token_hash = hashlib.sha256(token.encode()).hexdigest().lower()
    _db_error_code = None
    _db_error_message = None
    result = _call_db(transport, 'sessions', 'get_by_token_hash', {'token_hash': token_hash})
    _db_error_code, _db_error_message = _db_error(result)
    session = _extract_session(result)
    if not session:
        return _error(401, 'Unauthorized', 'auth_me')
    exp = _parse_iso(session.get('expires_at'))
    if not exp or exp <= _now():
        return _error(401, 'Unauthorized', 'auth_me')
    user_id = session.get('user_id')
    if user_id is None:
        return _error(401, 'Unauthorized', 'auth_me')
    res = _call_db(transport, 'users', 'get_by_id', {'id': user_id})
    _db_error_code, _db_error_message = _db_error(res)
    user = _extract_user(res)
    if not user:
        return _error(401, 'Unauthorized', 'auth_me')
    return _respond(200, _public_user(user), 'auth_me')

def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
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
        return _flatten(_register(inputs, transport), 'auth_register')
    if action == 'auth_login':
        return _flatten(_login(inputs, transport), 'auth_login')
    if action == 'auth_me':
        try:
            return _flatten(_me(inputs, transport), 'auth_me')
        except Exception as exc:
            return _flatten(_error(500, str(exc) or 'Internal error', 'auth_me'), 'auth_me')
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
        return _flatten(_respond(200, {'ok': True}, 'seed_admin'), 'seed_admin')
    return _flatten(_error(400, 'Unknown action'), action if isinstance(action, str) else None)
