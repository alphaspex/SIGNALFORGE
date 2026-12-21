import json
import hashlib
import hmac

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'email': 'string?', 'password': 'string?', 'name': 'string?', 'token': 'string?', 'actor_role': 'string?'})
    ctx.outputs({'ok': 'boolean', 'status': 'int', 'error': 'string?', 'token': 'string?', 'email': 'string?', 'name': 'string?', 'actor_role': 'string?', 'expires_at': 'int?'})
    ctx.uses('json')
    ctx.uses('hashlib')
    ctx.uses('hmac')
    ctx.data('auth-store.json')
# <<< declare_contract

# >>> handle
def handle(inputs, transport=None):
    # Stage1-ephemeral persistence: auth-store.json {users:{email_lower:{name,actor_role,password_hash,salt,created_at}},revoked_jti:[]}
    # Atomic read/write and write-back are asset/bridge responsibility; logic mutates inputs['_assets'] in place when possible, preserving str vs dict asset type.
    # PostgreSQL migration path: users(email PK,name,actor_role,password_hash,salt,created_at) + revoked_tokens(jti PK,exp).
    # GAP: only json/hashlib/hmac allowed, so os/time/secrets unavailable. Secret/time must be framework-injected via transport only (never inputs, to prevent client injection of secret/_now); otherwise consistent dev fallback secret and now=0 fallback are used. Dev secret is never returned/logged. Deterministic per-user salt limitation documented (no os/secrets for random salt).
    def err(status, msg):
        return {'ok': False, 'status': status, 'error': msg}
    def b64url_encode(data):
        alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
        out = ''
        i = 0
        while i < len(data):
            chunk = data[i:i+3]
            n = len(chunk)
            val = 0
            for b in chunk:
                val = (val << 8) | b
            val = val << (8 * (3 - n))
            out += alpha[(val >> 18) & 63]
            out += alpha[(val >> 12) & 63]
            if n > 1:
                out += alpha[(val >> 6) & 63]
            if n > 2:
                out += alpha[val & 63]
            i += 3
        return out
    def b64url_decode(s):
        alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_'
        rev = {}
        for idx, c in enumerate(alpha):
            rev[c] = idx
        s = s.strip()
        while s.endswith('='):
            s = s[:-1]
        out = bytearray()
        i = 0
        while i < len(s):
            chunk = s[i:i+4]
            if len(chunk) < 2:
                raise ValueError('bad base64')
            val = 0
            for c in chunk:
                if c not in rev:
                    raise ValueError('bad base64')
                val = (val << 6) | rev[c]
            bits = len(chunk) * 6
            nbytes = bits // 8
            val = val >> (bits - nbytes * 8)
            for shift in range((nbytes - 1) * 8, -1, -8):
                out.append((val >> shift) & 255)
            i += 4
        return bytes(out)
    if not isinstance(inputs, dict):
        return err(400, 'invalid request')
    t = transport if isinstance(transport, dict) else {}
    secret = t.get('secret') or t.get('_secret') or 'dev-fallback-secret-change-me'
    if not isinstance(secret, str) or not secret:
        secret = 'dev-fallback-secret-change-me'
    now = t.get('now', t.get('timestamp', t.get('time', 0)))
    if not isinstance(now, int) or isinstance(now, bool):
        try:
            now = int(now)
        except Exception:
            now = 0
    for k in ('email', 'password', 'name', 'token', 'actor_role'):
        v = inputs.get(k)
        if v is not None and not isinstance(v, str):
            return err(400, 'invalid field type')
    email_raw = inputs.get('email')
    password = inputs.get('password')
    name_raw = inputs.get('name')
    token = inputs.get('token')
    def present(v):
        return isinstance(v, str) and v.strip() != ''
    op_hint = t.get('operation') or t.get('op') or t.get('route_operation') or t.get('operation_hint')
    if op_hint is not None:
        if op_hint not in ('register', 'login', 'session_validation'):
            return err(400, 'unknown operation')
        op = op_hint
    else:
        has_token = present(token)
        has_email = present(email_raw)
        has_pw = present(password)
        has_name = present(name_raw)
        if has_token and not has_email and not has_pw and not has_name:
            op = 'session_validation'
        elif has_name and has_email and has_pw and not has_token:
            op = 'register'
        elif has_email and has_pw and not has_name and not has_token:
            op = 'login'
        else:
            return err(400, 'ambiguous or missing fields')
    assets = inputs.get('_assets') if isinstance(inputs.get('_assets'), dict) else {}
    raw_store = assets.get('auth-store.json') if isinstance(assets, dict) else None
    store = None
    if raw_store is None:
        store = {'users': {}, 'revoked_jti': []}
    elif isinstance(raw_store, dict):
        store = raw_store
        if not isinstance(store.get('users'), dict) or not isinstance(store.get('revoked_jti'), list):
            return err(500, 'corrupt store')
    elif isinstance(raw_store, str):
        if raw_store.strip() == '':
            store = {'users': {}, 'revoked_jti': []}
        else:
            try:
                store = json.loads(raw_store)
            except Exception:
                return err(500, 'corrupt store')
            if not isinstance(store, dict) or not isinstance(store.get('users'), dict) or not isinstance(store.get('revoked_jti'), list):
                return err(500, 'corrupt store')
    else:
        return err(500, 'corrupt store')
    def save_store():
        try:
            if isinstance(assets, dict):
                assets['auth-store.json'] = json.dumps(store) if isinstance(raw_store, str) else store
        except Exception:
            pass
    def normalize_email(v):
        return v.strip().lower() if isinstance(v, str) else ''
    def valid_email(e):
        if '@' not in e:
            return False
        local, domain = e.split('@', 1)
        return bool(local) and bool(domain) and '@' not in domain
    def make_token(sub, role):
        exp = now + 3600
        jti_src = sub + ':' + role + ':' + str(now) + ':' + str(exp)
        jti = hashlib.sha256(jti_src.encode()).hexdigest()[:32]
        payload = {'sub': sub, 'role': role, 'iat': now, 'exp': exp, 'jti': jti}
        payload_b64 = b64url_encode(json.dumps(payload, separators=(',', ':'), sort_keys=True).encode())
        sig = hmac.new(secret.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
        return payload_b64 + '.' + sig, exp, payload
    def hash_pw(pw, salt_hex):
        return hashlib.pbkdf2_hmac('sha256', pw.encode(), bytes.fromhex(salt_hex), 100000).hex()
    if op == 'register':
        if not present(email_raw) or not present(password) or not present(name_raw):
            return err(400, 'missing required fields')
        email = normalize_email(email_raw)
        if not valid_email(email):
            return err(400, 'invalid email')
        if len(password) < 8:
            return err(400, 'weak password')
        if email in store['users']:
            return err(409, 'email already registered')
        role = 'user'
        if t.get('actor_role_authorized') is True and inputs.get('actor_role') in ('user', 'admin'):
            role = inputs.get('actor_role')
        salt = hashlib.sha256(email.encode()).hexdigest()[:32]
        pw_hash = hash_pw(password, salt)
        store['users'][email] = {'name': name_raw.strip(), 'actor_role': role, 'password_hash': pw_hash, 'salt': salt, 'created_at': now}
        save_store()
        tok, exp, payload = make_token(email, role)
        return {'ok': True, 'status': 201, 'token': tok, 'email': email, 'name': name_raw.strip(), 'actor_role': role, 'expires_at': exp}
    if op == 'login':
        if not present(email_raw) or not present(password):
            return err(400, 'missing required fields')
        email = normalize_email(email_raw)
        if not valid_email(email):
            return err(400, 'invalid email')
        user = store['users'].get(email)
        if not isinstance(user, dict):
            dummy_salt = hashlib.sha256(email.encode()).hexdigest()[:32]
            dummy = hash_pw(password, dummy_salt)
            hmac.compare_digest(dummy, dummy)
            return err(401, 'invalid credentials')
        try:
            computed = hash_pw(password, user.get('salt', ''))
        except Exception:
            return err(500, 'corrupt store')
        if not hmac.compare_digest(computed, str(user.get('password_hash', ''))):
            return err(401, 'invalid credentials')
        role = user.get('actor_role', 'user')
        tok, exp, payload = make_token(email, role)
        return {'ok': True, 'status': 200, 'token': tok, 'email': email, 'name': user.get('name'), 'actor_role': role, 'expires_at': exp}
    if not present(token):
        return err(400, 'missing token')
    parts = token.strip().split('.')
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return err(401, 'invalid token')
    payload_b64, sig = parts
    expected = hmac.new(secret.encode(), payload_b64.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sig):
        return err(401, 'invalid token')
    try:
        payload = json.loads(b64url_decode(payload_b64).decode())
    except Exception:
        return err(401, 'invalid token')
    if not isinstance(payload, dict):
        return err(401, 'invalid token')
    sub = payload.get('sub'); role = payload.get('role'); exp = payload.get('exp'); iat = payload.get('iat'); jti = payload.get('jti')
    if not isinstance(sub, str) or not isinstance(role, str) or not isinstance(exp, int) or not isinstance(iat, int) or not isinstance(jti, str):
        return err(401, 'invalid token')
    if exp <= now or iat > now:
        return err(401, 'token expired or not yet valid')
    if jti in store.get('revoked_jti', []):
        return err(401, 'token revoked')
    email = normalize_email(sub)
    user = store['users'].get(email)
    if not isinstance(user, dict):
        return err(401, 'invalid token')
    if user.get('actor_role', 'user') != role:
        return err(401, 'invalid token')
    return {'ok': True, 'status': 200, 'email': email, 'name': user.get('name'), 'actor_role': role, 'expires_at': exp}
# <<< handle
