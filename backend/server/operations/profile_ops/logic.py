import os
from datetime import datetime, timezone

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/agent_profiles', 'actions': ['get_profile', 'ensure_default', 'update_profile']}]

ROUTES = {
    'get_profile': {
        'action': 'get_profile',
        'target': 'db/agent_profiles',
        'bridge_action': 'get_profile',
        'inputs': {},
        'outputs': {'id': 'int?', 'name': 'string?', 'description': 'string?', 'created_at': 'string?'},
    },
    'update_profile': {
        'action': 'update_profile',
        'target': 'db/agent_profiles',
        'bridge_action': 'update_profile',
        'inputs': {'name': 'string?', 'description': 'string?'},
        'outputs': {'id': 'int?', 'name': 'string?', 'description': 'string?', 'created_at': 'string?'},
    },
}

RULES = {
    'get_profile': {
        'auth': 'auth none; no auth check for either action.',
        'validation': 'No inputs required; ignore any inputs.',
        'flow': 'Call db/agent_profiles ensure_default with {created_at}, then get_profile with {}; fall back to ensure_default profile if get_profile profile missing; if still missing return {"error": "profile not found"} dict.',
        'output': 'Dict-only return: normalized profile dict directly with id,name,description,created_at when present, or {"error": message} dict. Never a tuple.',
    },
    'update_profile': {
        'auth': 'auth none; no auth check for either action.',
        'validation': 'At least one of name/description present and not None else {"error": "at least one of name or description is required"}. name must be string, trimmed non-empty, at most 500 chars. description must be string, at most 100000 chars, used as-is. Unknown fields ignored.',
        'flow': 'Call ensure_default, then get_profile (fallback to ensure_default profile), then update_profile with id plus present fields only.',
        'output': 'Dict-only return: normalized updated profile dict directly with id,name,description,created_at when present, or {"error": message} dict. Never a tuple.',
    },
}

_PROFILE_KEYS = ('id', 'name', 'description', 'created_at')


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _unwrap(result):
    if isinstance(result, (tuple, list)):
        for el in result:
            if isinstance(el, dict) and ('profile' in el or 'error' in el or any(k in el for k in _PROFILE_KEYS)):
                return _unwrap(el)
        for el in result:
            if isinstance(el, dict):
                return _unwrap(el)
        for el in result:
            if isinstance(el, (tuple, list)):
                unwrapped = _unwrap(el)
                if unwrapped is not None:
                    return unwrapped
        return None
    return result


def _extract_profile(result):
    result = _unwrap(result)
    if not isinstance(result, dict):
        return None
    if 'profile' in result:
        profile = _unwrap(result.get('profile'))
        if isinstance(profile, dict):
            return profile
        return None
    if any(k in result for k in _PROFILE_KEYS):
        return result
    return None


def _error_value(result):
    result = _unwrap(result)
    if isinstance(result, dict) and 'error' in result and result.get('error') is not None:
        return result.get('error')
    if isinstance(result, dict) and isinstance(result.get('profile'), dict):
        profile = result.get('profile')
        if 'error' in profile and profile.get('error') is not None:
            return profile.get('error')
    return None


def _normalize(profile):
    if not isinstance(profile, dict):
        return {'error': 'profile not found'}
    return {k: profile[k] for k in _PROFILE_KEYS if k in profile}


def _call_db(transport, action, payload):
    raw = transport['call_db']('db/agent_profiles', action, payload)
    unwrapped = _unwrap(raw)
    return unwrapped if unwrapped is not None else raw


def _handle_get_profile(inputs, transport):
    now_iso = _now_iso()
    try:
        ensure_result = _call_db(transport, 'ensure_default', {'created_at': now_iso})
    except Exception as e:
        return {'error': str(e)}
    err = _error_value(ensure_result)
    if err is not None:
        return {'error': str(err)}
    ensure_profile = _extract_profile(ensure_result)
    try:
        get_result = _call_db(transport, 'get_profile', {})
    except Exception as e:
        return {'error': str(e)}
    err = _error_value(get_result)
    if err is not None:
        return {'error': str(err)}
    profile = _extract_profile(get_result)
    if profile is None:
        profile = ensure_profile
    if profile is None:
        return {'error': 'profile not found'}
    return _normalize(profile)


def _handle_update_profile(inputs, transport):
    if not isinstance(inputs, dict):
        return {'error': 'at least one of name or description is required'}
    has_name = 'name' in inputs and inputs.get('name') is not None
    has_description = 'description' in inputs and inputs.get('description') is not None
    if not has_name and not has_description:
        return {'error': 'at least one of name or description is required'}
    trimmed_name = None
    description_value = None
    if has_name:
        name_value = inputs.get('name')
        if not isinstance(name_value, str):
            return {'error': 'name must be a string'}
        trimmed_name = name_value.strip()
        if not trimmed_name:
            return {'error': 'name must not be empty'}
        if len(trimmed_name) > 500:
            return {'error': 'name must be at most 500 characters'}
    if has_description:
        description_value = inputs.get('description')
        if not isinstance(description_value, str):
            return {'error': 'description must be a string'}
        if len(description_value) > 100000:
            return {'error': 'description must be at most 100000 characters'}
    now_iso = _now_iso()
    try:
        ensure_result = _call_db(transport, 'ensure_default', {'created_at': now_iso})
    except Exception as e:
        return {'error': str(e)}
    err = _error_value(ensure_result)
    if err is not None:
        return {'error': str(err)}
    ensure_profile = _extract_profile(ensure_result)
    try:
        get_result = _call_db(transport, 'get_profile', {})
    except Exception as e:
        return {'error': str(e)}
    err = _error_value(get_result)
    if err is not None:
        return {'error': str(err)}
    profile = _extract_profile(get_result)
    if profile is None:
        profile = ensure_profile
    if profile is None:
        return {'error': 'profile not found'}
    profile_id = profile.get('id') if isinstance(profile, dict) else None
    if profile_id is None:
        return {'error': 'profile not found'}
    args = {'id': profile_id}
    if has_name:
        args['name'] = trimmed_name
    if has_description:
        args['description'] = description_value
    try:
        update_result = _call_db(transport, 'update_profile', args)
    except Exception as e:
        return {'error': str(e)}
    err = _error_value(update_result)
    if err is not None:
        return {'error': str(err)}
    updated_profile = _extract_profile(update_result)
    if updated_profile is None:
        return {'error': 'profile not found'}
    return _normalize(updated_profile)


def handle(inputs, transport):
    if not isinstance(transport, dict):
        transport = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action and isinstance(inputs, dict):
        action = inputs.get('action')
    try:
        if action == 'get_profile':
            result = _handle_get_profile(inputs, transport)
        elif action == 'update_profile':
            result = _handle_update_profile(inputs, transport)
        else:
            return {'error': 'unknown action'}
    except Exception as e:
        return {'error': str(e)}
    if isinstance(result, dict):
        return result
    unwrapped = _unwrap(result)
    if isinstance(unwrapped, dict):
        return unwrapped
    return {'error': str(result) if result is not None else 'profile not found'}
