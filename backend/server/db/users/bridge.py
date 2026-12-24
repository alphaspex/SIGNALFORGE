ALLOWED_CALLERS = ['operations/auth', 'operations/comments', 'operations/projects', 'operations/tasks', 'operations/users']

ROUTES = []


def _merged(inputs):
    merged = {}
    for _k in ('body', 'data', 'params', 'request'):
        _v = inputs.get(_k)
        if isinstance(_v, dict):
            merged.update(_v)
    merged.update(inputs)
    return merged


def validate_create_user(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    data = _merged(inputs)
    name = data.get('name')
    if not isinstance(name, str) or not name.strip():
        return (False, 'name must be a non-empty string')
    email = data.get('email')
    if not isinstance(email, str) or not email.strip() or '@' not in email:
        return (False, 'email must be a non-empty string containing @')
    password_hash = data.get('password_hash')
    if not isinstance(password_hash, str) or not password_hash.strip():
        return (False, 'password_hash must be a non-empty string')
    role = data.get('role', 'member')
    if role not in (None, '', 'admin', 'member'):
        return (False, 'invalid_role')
    return (True, '')


def validate_get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    data = _merged(inputs)
    value = data.get('id')
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return (False, 'id must be an int > 0')
    return (True, '')


def validate_get_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    data = _merged(inputs)
    email = data.get('email')
    if not isinstance(email, str) or not email.strip():
        return (False, 'email must be a non-empty string')
    return (True, '')


def validate_exists_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    data = _merged(inputs)
    email = data.get('email')
    if not isinstance(email, str) or not email.strip():
        return (False, 'email must be a non-empty string')
    return (True, '')


def validate_set_role(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    data = _merged(inputs)
    value = data.get('id')
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return (False, 'id must be an int > 0')
    role = data.get('role')
    if role not in ('admin', 'member'):
        return (False, 'role must be admin or member')
    return (True, '')


RULES = [
    {'action': 'create_user', 'fn': 'validate_create_user'},
    {'action': 'get_by_id', 'fn': 'validate_get_by_id'},
    {'action': 'get_by_email', 'fn': 'validate_get_by_email'},
    {'action': 'exists_by_email', 'fn': 'validate_exists_by_email'},
    {'action': 'set_role', 'fn': 'validate_set_role'},
]
