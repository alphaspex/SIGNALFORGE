def _extract_token(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    headers = transport.get('headers') or {}
    low = {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
    auth = low.get('authorization')
    if auth:
        s = str(auth).strip()
        if s.lower().startswith('bearer '):
            tok = s[7:].strip()
            if tok:
                return tok
        elif s:
            return s
    cookie_hdr = low.get('cookie') or ''
    if cookie_hdr:
        for part in str(cookie_hdr).split(';'):
            if '=' in part:
                k, v = part.split('=', 1)
                if k.strip().lower() in ('session', 'token', 'access_token', 'jwt'):
                    v = v.strip()
                    if v:
                        return v
    cookies = transport.get('cookies') or {}
    if isinstance(cookies, dict):
        lowc = {str(k).lower(): v for k, v in cookies.items()}
        for k in ('session', 'token', 'access_token', 'jwt'):
            if lowc.get(k):
                return str(lowc[k])
    for src in (low, transport.get('query') or {}, transport.get('params') or {}, inputs):
        if isinstance(src, dict):
            lows = {str(k).lower(): v for k, v in src.items()}
            for k in ('token', 'reg_token', 'access_token'):
                if lows.get(k):
                    return str(lows[k])
    return None


def _actor_id(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    for src in (inputs, transport, transport.get('params') or {}, transport.get('query') or {}):
        if isinstance(src, dict):
            for k in ('_actor_id', 'actor_id', '_user_id', 'user_id', 'userId', 'uid'):
                v = src.get(k)
                if v:
                    return str(v)
    headers = transport.get('headers') or {}
    if isinstance(headers, dict):
        low = {str(k).lower(): v for k, v in headers.items()}
        for k in ('x-actor-id', 'x-user-id', 'x-userid', 'x-uid'):
            if low.get(k):
                return str(low[k])
    tok = _extract_token(inputs, transport)
    if tok:
        return tok
    cookies = transport.get('cookies') or {}
    if isinstance(cookies, dict):
        for k in ('_actor_id', 'actor_id', 'user_id', 'sid', 'session', 'session_id', 'auth_token', 'token', 'access_token'):
            if cookies.get(k):
                return str(cookies[k])
        for v in cookies.values():
            if v:
                return str(v)
    if inputs.get('id'):
        return str(inputs['id'])
    return None


def handle(inputs, transport):
    if transport.get('action') != 'logout':
        return {"_response": {"status": 404, "body": {"error": "not found"}, "headers": {}, "cookies": []}}
    actor = _actor_id(inputs, transport) or _extract_token(inputs, transport)
    if not actor:
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}, "headers": {}, "cookies": []}}
    cookies = transport.get('cookies') or {}
    known = ['sid', 'session', 'session_id', 'auth_token', 'token', 'access_token', 'JWT', 'jwt']
    to_clear = []
    for n in known + [n for n in cookies.keys() if cookies.get(n)]:
        if n not in to_clear:
            to_clear.append(n)
    cleared = [{'name': n, 'value': '', 'http_only': True, 'path': '/', 'max_age': 0} for n in to_clear]
    return {'success': True, '_response': {'status': 200, 'body': {'success': True}, 'headers': {}, 'cookies': cleared}}
