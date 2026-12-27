ALLOWED_CALLERS = ['profile_ops', 'dashboard_ops', 'export_ops', 'import_ops', 'reset_ops']
OUTBOUND_BRIDGES = []
ROUTES = ['get_profile', 'ensure_default', 'create_profile', 'update_profile', 'list_all', 'count_profiles', 'clear_all', 'insert_with_id']


def _as_dict(inputs):
    if inputs is None:
        return {}
    if isinstance(inputs, dict):
        return inputs
    return None


def _check_no_inputs(inputs):
    data = _as_dict(inputs)
    if data is None:
        return (False, 'inputs must be an object')
    if data:
        return (False, 'no inputs allowed')
    return (True, '')


def _check_unknown(data, allowed):
    for key in data:
        if key not in allowed:
            return (False, 'unexpected input: %s' % key)
    return (True, '')


def _check_required_nonempty_str(data, field):
    if field not in data:
        return (False, '%s is required' % field)
    value = data[field]
    if not isinstance(value, str):
        return (False, '%s must be a string' % field)
    if not value.strip():
        return (False, '%s must be non-empty' % field)
    return (True, '')


def _check_optional_str(data, field, nonempty=False):
    if field not in data:
        return (True, '')
    value = data[field]
    if not isinstance(value, str):
        return (False, '%s must be a string' % field)
    if nonempty and not value.strip():
        return (False, '%s must be non-empty' % field)
    return (True, '')


def _check_required_int(data, field):
    if field not in data:
        return (False, '%s is required' % field)
    value = data[field]
    if isinstance(value, bool) or not isinstance(value, int):
        return (False, '%s must be an int' % field)
    return (True, '')


def validate_no_auth_at_db_layer(inputs, transport):
    return (True, '')


def validate_single_row_default(inputs, transport):
    return (True, '')


def validate_get_profile(inputs, transport):
    return _check_no_inputs(inputs)


def validate_ensure_default(inputs, transport):
    data = _as_dict(inputs)
    if data is None:
        return (False, 'inputs must be an object')
    ok, err = _check_unknown(data, {'created_at'})
    if not ok:
        return (ok, err)
    return _check_required_nonempty_str(data, 'created_at')


def validate_create_profile(inputs, transport):
    data = _as_dict(inputs)
    if data is None:
        return (False, 'inputs must be an object')
    ok, err = _check_unknown(data, {'name', 'description', 'created_at'})
    if not ok:
        return (ok, err)
    ok, err = _check_required_nonempty_str(data, 'name')
    if not ok:
        return (ok, err)
    ok, err = _check_optional_str(data, 'description', nonempty=False)
    if not ok:
        return (ok, err)
    return _check_required_nonempty_str(data, 'created_at')


def validate_update_profile(inputs, transport):
    data = _as_dict(inputs)
    if data is None:
        return (False, 'inputs must be an object')
    ok, err = _check_unknown(data, {'id', 'name', 'description'})
    if not ok:
        return (ok, err)
    ok, err = _check_required_int(data, 'id')
    if not ok:
        return (ok, err)
    ok, err = _check_optional_str(data, 'name', nonempty=True)
    if not ok:
        return (ok, err)
    return _check_optional_str(data, 'description', nonempty=False)


def validate_list_all(inputs, transport):
    return _check_no_inputs(inputs)


def validate_count_profiles(inputs, transport):
    return _check_no_inputs(inputs)


def validate_clear_all(inputs, transport):
    return _check_no_inputs(inputs)


def validate_insert_with_id(inputs, transport):
    data = _as_dict(inputs)
    if data is None:
        return (False, 'inputs must be an object')
    ok, err = _check_unknown(data, {'id', 'name', 'description', 'created_at'})
    if not ok:
        return (ok, err)
    ok, err = _check_required_int(data, 'id')
    if not ok:
        return (ok, err)
    ok, err = _check_required_nonempty_str(data, 'name')
    if not ok:
        return (ok, err)
    ok, err = _check_optional_str(data, 'description', nonempty=False)
    if not ok:
        return (ok, err)
    return _check_required_nonempty_str(data, 'created_at')


RULES = [
    {'name': 'single_row_default', 'fn': 'validate_single_row_default'},
    {'name': 'no_auth_at_db_layer', 'fn': 'validate_no_auth_at_db_layer'},
    {'action': 'get_profile', 'fn': 'validate_get_profile'},
    {'action': 'ensure_default', 'fn': 'validate_ensure_default'},
    {'action': 'create_profile', 'fn': 'validate_create_profile'},
    {'action': 'update_profile', 'fn': 'validate_update_profile'},
    {'action': 'list_all', 'fn': 'validate_list_all'},
    {'action': 'count_profiles', 'fn': 'validate_count_profiles'},
    {'action': 'clear_all', 'fn': 'validate_clear_all'},
    {'action': 'insert_with_id', 'fn': 'validate_insert_with_id'},
]
