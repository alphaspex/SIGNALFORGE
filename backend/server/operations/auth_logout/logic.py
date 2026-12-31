def handle(inputs, transport):
    if transport.get('action') != 'logout':
        return {"_response": {"status": 404, "body": {"error": "not found"}, "headers": {}, "cookies": []}}
    cookies = transport.get('cookies') or {}
    headers = transport.get('headers') or {}
    auth_header = headers.get('authorization') or headers.get('Authorization') or ''
    known = ['sid', 'session', 'session_id', 'auth_token', 'token', 'access_token']
    present = [n for n in known if cookies.get(n)]
    has_bearer = bool(auth_header) and auth_header.lower().startswith('bearer ')
    if not present and not has_bearer:
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}, "headers": {}, "cookies": []}}
    to_clear = present or ['sid']
    cleared = [{'name': n, 'value': '', 'http_only': True, 'path': '/', 'max_age': 0} for n in to_clear]
    return {'success': True, '_response': {'status': 200, 'body': {'success': True}, 'headers': {}, 'cookies': cleared}}
