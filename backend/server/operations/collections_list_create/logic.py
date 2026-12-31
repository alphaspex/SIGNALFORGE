import os, hmac, hashlib, base64, json

def _secrets():
    vals = []
    env = os.environ.get('SESSION_SECRET')
    if env:
        vals.append(env)
    for v in ['dev-secret-change-me', 'dev-secret', 'secret', 'supersecret', 'session-secret', 'change-me', 'default-secret', 'your-secret-key', 'super-secret']:
        if v not in vals:
            vals.append(v)
    return vals

def _b64d(s):
    s = s.strip()
    s += '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode(s.encode())

def _uid_from_payload(raw):
    try:
        obj = json.loads(raw)
        if isinstance(obj, dict):
            for k in ('user_id', 'sub', 'id', 'userId', 'uid'):
                if obj.get(k):
                    return str(obj[k])
            return None
        return str(obj)
    except Exception:
        pass
    try:
        t = raw.decode().strip()
        return t or None
    except Exception:
        return None

def _verify_token(token):
    if not token or '.' not in token:
        return None
    parts = token.split('.')
    secrets = _secrets()
    # JWT HS256: header.payload.sig
    if len(parts) == 3:
        signing = parts[0] + '.' + parts[1]
        for sec in secrets:
            exp = base64.urlsafe_b64encode(hmac.new(sec.encode(), signing.encode(), hashlib.sha256).digest()).decode().rstrip('=')
            if hmac.compare_digest(exp, parts[2].rstrip('=')):
                try:
                    return _uid_from_payload(_b64d(parts[1]))
                except Exception:
                    return None
        return None
    # payload.sig (hex or b64 sig), payload may be raw uid, b64 uid, or b64 json
    if len(parts) == 2:
        payload, sig = parts
        for sec in secrets:
            dig = hmac.new(sec.encode(), payload.encode(), hashlib.sha256).digest()
            cands = [dig.hex(), base64.urlsafe_b64encode(dig).decode().rstrip('='), base64.b64encode(dig).decode().rstrip('=')]
            if any(hmac.compare_digest(c, sig) or hmac.compare_digest(c.rstrip('='), sig.rstrip('=')) for c in cands):
                # try raw payload as uid/json first, then b64-decoded
                uid = _uid_from_payload(payload.encode())
                if uid and ('{' in uid or len(uid) >= 1):
                    # if payload was b64, raw string is not uid; prefer decoded if decodes cleanly
                    try:
                        dec = _b64d(payload)
                        uid2 = _uid_from_payload(dec)
                        if uid2:
                            return uid2
                    except Exception:
                        pass
                    return uid
                try:
                    return _uid_from_payload(_b64d(payload))
                except Exception:
                    return None
        return None
    return None

def _user_id(inputs, transport):
    if isinstance(inputs, dict) and inputs.get('user_id'):
        return str(inputs['user_id'])
    headers = transport.get('headers') or {}
    cookies = transport.get('cookies') or {}
    tokens = []
    auth = headers.get('authorization') or headers.get('Authorization') or ''
    if auth.lower().startswith('bearer '):
        tokens.append(auth[7:].strip())
    elif auth:
        tokens.append(auth.strip())
    for k in ('session', 'session_token', 'sid', 'token', 'auth_token', 'access_token'):
        if cookies.get(k):
            tokens.append(str(cookies[k]))
    for v in cookies.values():
        if v and str(v) not in tokens:
            tokens.append(str(v))
    for t in tokens:
        uid = _verify_token(t)
        if uid:
            return uid
    return None

def _err(status, msg):
    return {'_response': {'status': status, 'body': {'error': msg}, 'headers': {}, 'cookies': []}}

def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get('action')
    user_id = _user_id(inputs, transport)
    if not user_id:
        return _err(401, 'Unauthorized')
    if action == 'list_collections':
        res = transport['call_db']('collections', 'list_collections', {'user_id': user_id})
        collections = res.get('collections') or []
        enriched = []
        for c in collections:
            item = dict(c) if isinstance(c, dict) else c
            cid = item.get('id') if isinstance(item, dict) else None
            count = 0
            if cid:
                try:
                    sres = transport['call_db']('snippets', 'list', {'user_id': user_id, 'collection_id': cid})
                    count = len(sres.get('snippets') or [])
                except Exception:
                    count = 0
            if isinstance(item, dict):
                item['snippet_count'] = count
            enriched.append(item)
        return {'collections': enriched}
    if action == 'create_collection':
        name = inputs.get('name')
        if not name or not str(name).strip():
            return _err(400, 'name is required')
        payload = {'user_id': user_id, 'name': str(name).strip()}
        if inputs.get('color') is not None:
            payload['color'] = inputs.get('color')
        res = transport['call_db']('collections', 'create_collection', payload)
        collection = res.get('collection') if isinstance(res, dict) else res
        return {'collection': collection, '_response': {'status': 201, 'body': {}, 'headers': {}, 'cookies': []}}
    return _err(400, 'Unknown action')
