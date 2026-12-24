ALLOWED_CALLERS = ['operations/auth', 'operations/users', 'operations/projects', 'operations/tasks', 'operations/comments']

ROUTES = [{'route_id': 'create_user', 'action': 'create_user', 'path': '/create_user'}, {'route_id': 'get_by_id', 'action': 'get_by_id', 'path': '/get_by_id'}, {'route_id': 'get_by_email', 'action': 'get_by_email', 'path': '/get_by_email'}, {'route_id': 'list_users', 'action': 'list_users', 'path': '/list_users'}, {'route_id': 'exists_by_email', 'action': 'exists_by_email', 'path': '/exists_by_email'}, {'route_id': 'count_admins', 'action': 'count_admins', 'path': '/count_admins'}, {'route_id': 'set_role', 'action': 'set_role', 'path': '/set_role'}]


def validate_create_user(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    name = inputs.get('name')
    if not isinstance(name, str) or not name.strip():
        return (False, 'name must be a non-empty string')
    email = inputs.get('email')
    if not isinstance(email, str) or not email.strip() or '@' not in email:
        return (False, 'email must be a non-empty string containing @')
    password_hash = inputs.get('password_hash')
    if not isinstance(password_hash, str) or not password_hash.strip():
        return (False, 'password_hash must be a non-empty string')
    role = inputs.get('role', 'member')
    if role is not None and role not in ('admin', 'member'):
        return (False, 'role must be admin or member')
    return (True, '')


def validate_get_by_id(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    value = inputs.get('id')
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return (False, 'id must be an int > 0')
    return (True, '')


def validate_get_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    email = inputs.get('email')
    if not isinstance(email, str) or not email.strip():
        return (False, 'email must be a non-empty string')
    return (True, '')


def validate_exists_by_email(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    email = inputs.get('email')
    if not isinstance(email, str) or not email.strip():
        return (False, 'email must be a non-empty string')
    return (True, '')


def validate_set_role(inputs, transport):
    if not isinstance(inputs, dict):
        return (False, 'inputs must be a dict')
    value = inputs.get('id')
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return (False, 'id must be an int > 0')
    role = inputs.get('role')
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
