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
        'outputs': {'profile': 'dict'},
    },
    'update_profile': {
        'action': 'update_profile',
        'target': 'db/agent_profiles',
        'bridge_action': 'update_profile',
        'inputs': {'name': 'string?', 'description': 'string?'},
        'outputs': {'profile': 'dict'},
    },
}

RULES = {
    'get_profile': {
        'auth': 'If AGENT_PASSCODE env is non-empty, require header X-Agent-Passcode matching it; otherwise 401 {"error": "unauthorized"}. No auth required if env empty.',
        'validation': 'No inputs required; ignore any inputs except headers for auth.',
        'flow': 'Call db/agent_profiles ensure_default with {created_at}, then get_profile with {}; fall back to ensure_default profile if get_profile profile missing; if still missing 500 profile not found.',
        'output': '200 with profile object directly normalized to id,name,description,created_at when present.',
    },
    'update_profile': {
        'auth': 'If AGENT_PASSCODE env is non-empty, require header X-Agent-Passcode matching it; otherwise 401 {"error": "unauthorized"}. No auth required if env empty.',
        'validation': 'At least one of name/description present and not None else 400. name must be string, trimmed non-empty, at most 500 chars. description must be string, at most 100000 chars, used as-is. Unknown fields ignored.',
        'flow': 'Call ensure_default, then get_profile (fallback to ensure_default profile), then update_profile with id plus present fields only.',
        'output': '200 with updated profile object directly normalized to id,name,description,created_at when present.',
    },
}

_PROFILE_KEYS = ('id', 'name', 'description', 'created_at')


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def _get_headers(inputs, transport):
    headers = {}
    if isinstance(inputs, dict) and isinstance(inputs.get('headers'), dict):
        headers = inputs.get('headers')
    elif isinstance(transport, dict) and isinstance(transport.get('headers'), dict):
        headers = transport.get('headers')
    normalized = {}
    for k, v in headers.items():
        try:
            normalized[str(k).lower()] = v
        except Exception:
            continue
    return normalized


def _check_auth(inputs, transport):
    passcode = os.environ.get('AGENT_PASSCODE', '')
    if not passcode:
        return None
    headers = _get_headers(inputs, transport)
    provided = headers.get('x-agent-passcode')
    if provided != passcode:
        return (401, {'error': 'unauthorized'})
    return None


def _extract_profile(result):
    if not isinstance(result, dict):
        return None
    if 'profile' in result:
        profile = result.get('profile')
        if isinstance(profile, dict):
            return profile
        return None
    if any(k in result for k in _PROFILE_KEYS):
        return result
    return None


def _error_value(result):
    if isinstance(result, dict) and 'error' in result and result.get('error') is not None:
        return result.get('error')
    return None


def _normalize(profile):
    return {k: profile[k] for k in _PROFILE_KEYS if k in profile}


def _call_db(transport, action, payload):
    return transport['call_db']('db/agent_profiles', action, payload)


def _handle_get_profile(inputs, transport):
    auth_error = _check_auth(inputs, transport)
    if auth_error is not None:
        return auth_error
    now_iso = _now_iso()
    try:
        ensure_result = _call_db(transport, 'ensure_default', {'created_at': now_iso})
    except Exception as e:
        return (500, {'error': str(e)})
    err = _error_value(ensure_result)
    if err is not None:
        return (500, {'error': str(err)})
    ensure_profile = _extract_profile(ensure_result)
    try:
        get_result = _call_db(transport, 'get_profile', {})
    except Exception as e:
        return (500, {'error': str(e)})
    err = _error_value(get_result)
    if err is not None:
        return (500, {'error': str(err)})
    profile = _extract_profile(get_result)
    if profile is None:
        profile = ensure_profile
    if profile is None:
        return (500, {'error': 'profile not found'})
    return (200, _normalize(profile))


def _handle_update_profile(inputs, transport):
    auth_error = _check_auth(inputs, transport)
    if auth_error is not None:
        return auth_error
    if not isinstance(inputs, dict):
        return (400, {'error': 'at least one of name or description is required'})
    has_name = 'name' in inputs and inputs.get('name') is not None
    has_description = 'description' in inputs and inputs.get('description') is not None
    if not has_name and not has_description:
        return (400, {'error': 'at least one of name or description is required'})
    trimmed_name = None
    description_value = None
    if has_name:
        name_value = inputs.get('name')
        if not isinstance(name_value, str):
            return (400, {'error': 'name must be a string'})
        trimmed_name = name_value.strip()
        if not trimmed_name:
            return (400, {'error': 'name must not be empty'})
        if len(trimmed_name) > 500:
            return (400, {'error': 'name must be at most 500 characters'})
    if has_description:
        description_value = inputs.get('description')
        if not isinstance(description_value, str):
            return (400, {'error': 'description must be a string'})
        if len(description_value) > 100000:
            return (400, {'error': 'description must be at most 100000 characters'})
    now_iso = _now_iso()
    try:
        ensure_result = _call_db(transport, 'ensure_default', {'created_at': now_iso})
    except Exception as e:
        return (500, {'error': str(e)})
    err = _error_value(ensure_result)
    if err is not None:
        return (500, {'error': str(err)})
    ensure_profile = _extract_profile(ensure_result)
    try:
        get_result = _call_db(transport, 'get_profile', {})
    except Exception as e:
        return (500, {'error': str(e)})
    err = _error_value(get_result)
    if err is not None:
        return (500, {'error': str(err)})
    profile = _extract_profile(get_result)
    if profile is None:
        profile = ensure_profile
    if profile is None:
        return (500, {'error': 'profile not found'})
    profile_id = profile.get('id') if isinstance(profile, dict) else None
    if profile_id is None:
        return (500, {'error': 'profile not found'})
    args = {'id': profile_id}
    if has_name:
        args['name'] = trimmed_name
    if has_description:
        args['description'] = description_value
    try:
        update_result = _call_db(transport, 'update_profile', args)
    except Exception as e:
        return (500, {'error': str(e)})
    err = _error_value(update_result)
    if err is not None:
        return (500, {'error': str(err)})
    updated_profile = _extract_profile(update_result)
    if updated_profile is None:
        return (500, {'error': 'profile not found'})
    return (200, _normalize(updated_profile))


def handle(inputs, transport):
    if not isinstance(transport, dict):
        transport = {}
    action = None
    if isinstance(transport, dict):
        action = transport.get('action')
    if not action and isinstance(inputs, dict):
        action = inputs.get('action')
    if action == 'get_profile':
        return _handle_get_profile(inputs, transport)
    if action == 'update_profile':
        return _handle_update_profile(inputs, transport)
    return (400, {'error': 'unknown action'})
