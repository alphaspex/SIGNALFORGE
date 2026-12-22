# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/auth/signup', 'POST', 'auth_signup')
    ctx.route('/auth/login', 'POST', 'auth_login')
    ctx.route('/auth/google', 'POST', 'auth_google')
    ctx.route('/auth/forgot-password', 'POST', 'auth_forgot_password')
    ctx.route('/auth/me', 'GET', 'auth_me')
    ctx.route('/auth/logout', 'POST', 'auth_logout')
    ctx.feeds('auth_api')
    ctx.validate({'action': 'string?', 'email': 'string?', 'password': 'string?', 'confirm_password': 'string?', 'role': 'string?', 'google_id': 'string?', 'reset_token': 'string?'})
# <<< declare_bridge

# >>> apply_inferred_action
def apply_inferred_action(payload=None, route_id=None, action=None, *args, **kwargs):
    route_to_action = {'auth_signup': 'signup', 'auth_login': 'login', 'auth_google': 'google', 'auth_forgot_password': 'forgot-password', 'auth_me': 'me', 'auth_logout': 'logout'}
    data = {}
    if isinstance(payload, dict):
        data = dict(payload)
    if kwargs:
        for k, v in kwargs.items():
            data.setdefault(k, v)
    if route_id is None and args:
        route_id = args[0]
    inferred = route_to_action.get(route_id) if isinstance(route_id, str) else None
    explicit = data.get('action')
    if explicit is None or (isinstance(explicit, str) and not explicit.strip()):
        if action and isinstance(action, str) and action.strip():
            data['action'] = action
        elif inferred:
            data['action'] = inferred
    return data
# <<< apply_inferred_action

# >>> shape_auth_response
def shape_auth_response(result=None, route_id=None, *args, **kwargs):
    body = dict(result) if isinstance(result, dict) else {'success': False, 'error': 'invalid_response'}
    body.pop('password', None)
    body.pop('confirm_password', None)
    if isinstance(body.get('user'), dict):
        user = dict(body['user'])
        user.pop('password', None)
        user.pop('confirm_password', None)
        body['user'] = user
    if body.get('success') is True:
        return (200, body)
    if route_id == 'auth_me':
        return (401, body)
    if route_id == 'auth_login':
        return (401, body)
    return (400, body)
# <<< shape_auth_response
