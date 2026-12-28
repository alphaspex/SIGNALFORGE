FEEDS = 'operations/profile'
feeds = FEEDS
SERVICE_KEY = FEEDS

OUTBOUND_BRIDGES = ['db/user_profiles']
ALLOWED_CALLERS = []


def _resolve_user_id(transport):
    if not isinstance(transport, dict):
        return None
    uid = transport.get('user_id')
    if uid is not None and uid != '':
        return uid
    auth = transport.get('auth')
    if isinstance(auth, dict):
        uid = auth.get('user_id')
        if uid is not None and uid != '':
            return uid
    session = transport.get('session')
    if isinstance(session, dict):
        uid = session.get('user_id')
        if uid is not None and uid != '':
            return uid
    user = transport.get('user')
    if isinstance(user, dict):
        uid = user.get('id')
        if uid is not None and uid != '':
            return uid
        uid = user.get('user_id')
        if uid is not None and uid != '':
            return uid
    return None


def validate_load_profile(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'invalid_inputs')
    if 'user_id' in inputs:
        return (False, 'forbidden_user_id')
    allowed = {'action'}
    if set(inputs.keys()) - allowed:
        return (False, 'invalid_fields')
    if _resolve_user_id(transport) is None:
        return (False, 'unauthenticated')
    return (True, '')


def validate_save_profile(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'invalid_inputs')
    if _resolve_user_id(transport) is None:
        return (False, 'unauthenticated')
    if 'user_id' in inputs:
        return (False, 'forbidden_user_id')
    allowed = {'action', 'first_name', 'last_name', 'age', 'nickname'}
    if set(inputs.keys()) - allowed:
        return (False, 'invalid_fields')
    for field in ('first_name', 'last_name', 'nickname'):
        if field in inputs:
            value = inputs[field]
            if value is not None and not isinstance(value, str):
                return (False, 'invalid_fields')
    if 'age' in inputs:
        age = inputs['age']
        if age is not None:
            if type(age) is not int:
                return (False, 'invalid_age')
            if age < 0 or age > 150:
                return (False, 'invalid_age')
    return (True, '')


RULES = [
    {'action': 'load_profile', 'route_id': 'profile_load', 'fn': 'validate_load_profile'},
    {'action': 'save_profile', 'route_id': 'profile_save', 'fn': 'validate_save_profile'},
]

ROUTES = [
    {
        'route_id': 'profile_load',
        'method': 'GET',
        'path': '/api/profile/load',
        'action': 'load_profile',
        'auth': 'required',
        'inputs': {},
        'rules': [{'fn': 'validate_load_profile'}],
    },
    {
        'route_id': 'profile_save',
        'method': 'POST',
        'path': '/api/profile/save',
        'action': 'save_profile',
        'auth': 'required',
        'inputs': {
            'first_name': 'string?',
            'last_name': 'string?',
            'age': 'int?',
            'nickname': 'string?',
        },
        'rules': [{'fn': 'validate_save_profile'}],
    },
]
