import os

ALLOWED_CALLERS = ['frontend']

OUTBOUND_BRIDGES = [{'target': 'db/settings', 'actions': ['ensure_defaults', 'get_all', 'set_setting', 'set_many']}]

ROUTES = {
    'get_settings': {
        'method': 'GET',
        'inputs': {},
        'outputs': {'status_code': 'int', 'theme': 'string?', 'density': 'string?', 'error': 'string?'},
    },
    'update_settings': {
        'method': 'PUT',
        'inputs': {'theme': 'string?', 'density': 'string?'},
        'outputs': {'status_code': 'int', 'theme': 'string?', 'density': 'string?', 'error': 'string?'},
    },
}

RULES = {
    'get_settings': ['passcode_required_if_env_set', 'no_inputs'],
    'update_settings': ['passcode_required_if_env_set', 'reject_unknown_keys', 'require_at_least_one_of_theme_density', 'theme_in_light_dark_system', 'density_in_comfortable_compact', 'reject_non_string_values'],
}

declarations = {
    'inputs': {'theme': 'string?', 'density': 'string?'},
    'outputs': {'status_code': 'int', 'theme': 'string?', 'density': 'string?', 'error': 'string?'},
    'actions': {
        'get_settings': {
            'inputs': {},
            'outputs': {'status_code': 'int', 'theme': 'string?', 'density': 'string?', 'error': 'string?'},
        },
        'update_settings': {
            'inputs': {'theme': 'string?', 'density': 'string?'},
            'outputs': {'status_code': 'int', 'theme': 'string?', 'density': 'string?', 'error': 'string?'},
        },
    },
}


def _get_header(transport, name):
    headers = None
    if transport is not None:
        try:
            if isinstance(transport, dict):
                headers = transport.get('headers')
            else:
                headers = getattr(transport, 'headers', None)
                if headers is None:
                    try:
                        headers = transport.get('headers')
                    except Exception:
                        headers = None
        except Exception:
            headers = None
    if headers is None:
        return None
    try:
        if isinstance(headers, dict):
            if name in headers:
                return headers.get(name)
            lower_name = name.lower()
            if lower_name in headers:
                return headers.get(lower_name)
            for key in headers.keys():
                if isinstance(key, str) and key.lower() == lower_name:
                    return headers.get(key)
            return None
        # Non-dict mapping-like headers
        try:
            value = headers.get(name)
            if value is not None:
                return value
        except Exception:
            pass
        try:
            keys = list(headers.keys())
        except Exception:
            return None
        lower_name = name.lower()
        for key in keys:
            if isinstance(key, str) and key.lower() == lower_name:
                try:
                    return headers.get(key)
                except Exception:
                    return getattr(headers, key, None)
        return None
    except Exception:
        return None


def _check_auth(transport):
    expected = os.environ.get('AGENT_PASSCODE', '')
    if not expected:
        return None
    provided = _get_header(transport, 'X-Agent-Passcode')
    if provided is None:
        provided = _get_header(transport, 'x-agent-passcode')
    if provided != expected:
        return {'status_code': 401, 'error': 'unauthorized'}
    return None


def _extract_settings(result):
    if isinstance(result, dict) and 'settings' in result:
        settings = result.get('settings')
        return dict(settings) if isinstance(settings, dict) else {}
    if isinstance(result, dict):
        return dict(result)
    return {}


def _flatten(settings):
    flat = dict(settings) if isinstance(settings, dict) else {}
    if not flat.get('theme'):
        flat['theme'] = 'system'
    if not flat.get('density'):
        flat['density'] = 'comfortable'
    flat['status_code'] = 200
    return flat


def handle(inputs, transport):
    auth_error = _check_auth(transport)
    if auth_error is not None:
        return auth_error
    if not isinstance(inputs, dict):
        inputs = {}
    action = None
    try:
        if isinstance(transport, dict):
            action = transport.get('action')
        else:
            action = getattr(transport, 'action', None)
    except Exception:
        action = None
    if not action:
        action = inputs.get('action')
    if action == 'get_settings':
        ensure_result = transport['call_db']('db/settings:ensure_defaults', {})
        get_result = transport['call_db']('db/settings:get_all', {})
        settings = _extract_settings(ensure_result)
        settings.update(_extract_settings(get_result))
        return _flatten(settings)
    if action == 'update_settings':
        provided = {k: v for k, v in inputs.items() if k != 'action'}
        unknown = [k for k in provided.keys() if k not in ('theme', 'density')]
        if unknown:
            return {'status_code': 400, 'error': 'unknown key: ' + str(unknown[0])}
        if 'theme' not in provided and 'density' not in provided:
            return {'status_code': 400, 'error': 'at least one of theme or density is required'}
        for key, value in provided.items():
            if not isinstance(value, str):
                return {'status_code': 400, 'error': key + ' must be a string'}
        if 'theme' in provided and provided['theme'] not in ('light', 'dark', 'system'):
            return {'status_code': 400, 'error': 'theme must be one of light, dark, system'}
        if 'density' in provided and provided['density'] not in ('comfortable', 'compact'):
            return {'status_code': 400, 'error': 'density must be one of comfortable, compact'}
        only_provided = {k: provided[k] for k in ('theme', 'density') if k in provided}
        transport['call_db']('db/settings:set_many', {'settings': only_provided})
        ensure_result = transport['call_db']('db/settings:ensure_defaults', {})
        get_result = transport['call_db']('db/settings:get_all', {})
        settings = _extract_settings(ensure_result)
        settings.update(_extract_settings(get_result))
        if not settings:
            settings = dict(only_provided)
        return _flatten(settings)
    return {'status_code': 400, 'error': 'unknown action'}
