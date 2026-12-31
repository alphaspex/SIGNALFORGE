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
        auth = low.get('authorization') or ''
        if auth and str(auth).lower().startswith('bearer '):
            tok = str(auth)[7:].strip()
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
    # inputs id as last resort (only if explicitly actor-like context present)
    if inputs.get('id'):
        return str(inputs['id'])
    return None


def handle(inputs, transport):
    if transport.get('action') != 'logout':
        return {"_response": {"status": 404, "body": {"error": "not found"}, "headers": {}, "cookies": []}}
    actor = _actor_id(inputs, transport)
    if not actor:
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}, "headers": {}, "cookies": []}}
    cookies = transport.get('cookies') or {}
    known = ['sid', 'session', 'session_id', 'auth_token', 'token', 'access_token']
    to_clear = []
    for n in known + [n for n in cookies.keys() if cookies.get(n)]:
        if n not in to_clear:
            to_clear.append(n)
    cleared = [{'name': n, 'value': '', 'http_only': True, 'path': '/', 'max_age': 0} for n in to_clear]
    return {'success': True, '_response': {'status': 200, 'body': {'success': True}, 'headers': {}, 'cookies': cleared}}
