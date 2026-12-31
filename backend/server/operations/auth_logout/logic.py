def handle(inputs, transport):
    if transport.get('action') != 'logout':
        return {"_response": {"status": 404, "body": {"error": "not found"}, "headers": {}, "cookies": []}}
    cookies = transport.get('cookies') or {}
    headers = transport.get('headers') or {}
    auth_header = headers.get('authorization') or headers.get('Authorization') or ''
    known = ['sid', 'session', 'session_id', 'auth_token', 'token', 'access_token']
    present = [n for n in known if cookies.get(n)]
    # Any non-empty cookie counts as a session signal if name is unknown
    if not present:
        present = [n for n, v in cookies.items() if v]
    has_bearer = bool(auth_header) and auth_header.lower().startswith('bearer ')
    if not present and not has_bearer:
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}, "headers": {}, "cookies": []}}
    to_clear = present if present else ['sid']
    if 'sid' not in to_clear:
        to_clear = ['sid'] + to_clear
    cleared = [{'name': n, 'value': '', 'http_only': True, 'path': '/', 'max_age': 0} for n in to_clear]
    return {'success': True, '_response': {'status': 200, 'body': {'success': True}, 'headers': {}, 'cookies': cleared}}
