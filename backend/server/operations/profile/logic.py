def _resolve_user_id(transport):
    if not isinstance(transport, dict):
        return None
    # (a) transport['user_id']
    uid = transport.get('user_id')
    if uid is not None and uid != '':
        return uid
    # (b) transport['auth']['user_id']
    auth = transport.get('auth')
    if isinstance(auth, dict):
        uid = auth.get('user_id')
        if uid is not None and uid != '':
            return uid
    # (c) transport['session']['user_id']
    session = transport.get('session')
    if isinstance(session, dict):
        uid = session.get('user_id')
        if uid is not None and uid != '':
            return uid
    # (d) transport['user']['id'] / ['user_id']
    user = transport.get('user')
    if isinstance(user, dict):
        uid = user.get('id')
        if uid is not None and uid != '':
            return uid
        uid = user.get('user_id')
        if uid is not None and uid != '':
            return uid
    return None


def _is_empty_uid(uid):
    if uid is None:
        return True
    if isinstance(uid, str) and uid.strip() == '':
        return True
    return False


def _profile_complete(row):
    if row is None:
        return False
    if not isinstance(row, dict):
        return False
    first_name = row.get('first_name')
    last_name = row.get('last_name')
    nickname = row.get('nickname')
    age = row.get('age')
    if first_name is None or str(first_name).strip() == '':
        return False
    if last_name is None or str(last_name).strip() == '':
        return False
    if nickname is None or str(nickname).strip() == '':
        return False
    if age is None:
        return False
    return True


def _result(row):
    complete = _profile_complete(row)
    return {
        'profile': row,
        'profile_complete': complete,
        'next': 'home' if complete else 'set-profile',
    }


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = inputs.get('action', transport.get('action') if isinstance(transport, dict) else None)
    if action not in ['load_profile', 'save_profile']:
        return {'error': 'unknown_action', 'status': 400}
    user_id = _resolve_user_id(transport)
    if _is_empty_uid(user_id):
        return {'error': 'unauthenticated', 'status': 401}
    if action == 'load_profile':
        row = transport['call_db']('db/user_profiles', 'get_profile_by_user_id', {'user_id': user_id})
        return _result(row)
    # save_profile
    if 'user_id' in inputs:
        return {'error': 'forbidden_user_id', 'status': 400}
    allowed = {'action', 'first_name', 'last_name', 'age', 'nickname'}
    if set(inputs.keys()) - allowed:
        return {'error': 'invalid_fields', 'status': 400}
    upsert_args = {'user_id': user_id}
    for field in ('first_name', 'last_name', 'nickname'):
        if field in inputs:
            value = inputs[field]
            if value is None:
                upsert_args[field] = ''
            elif not isinstance(value, str):
                return {'error': 'invalid_fields', 'status': 400}
            else:
                upsert_args[field] = value.strip()
    if 'age' in inputs:
        age = inputs['age']
        if age is not None:
            if type(age) is not int:
                return {'error': 'invalid_age', 'status': 400}
            if age < 0 or age > 150:
                return {'error': 'invalid_age', 'status': 400}
            upsert_args['age'] = age
        else:
            upsert_args['age'] = None
    transport['call_db']('db/user_profiles', 'upsert_profile', upsert_args)
    row = transport['call_db']('db/user_profiles', 'get_profile_by_user_id', {'user_id': user_id})
    return _result(row)
