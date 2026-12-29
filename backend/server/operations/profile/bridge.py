import os

ROUTES = [{'route_id': 'profile_me', 'method': 'GET', 'path': '/api/profile/me', 'action': 'profile_me', 'auth': 'required'}, {'route_id': 'profile_save', 'method': 'POST', 'path': '/api/profile/save', 'action': 'profile_save', 'auth': 'required'}]
OUTBOUND_BRIDGES = ['db/users']
ALLOWED_CALLERS = []
FEEDS = 'operations/profile'
RULES = [
    {'route_id': 'profile_me', 'action': 'profile_me', 'fn': 'require_auth'},
    {'route_id': 'profile_me', 'action': 'profile_me', 'fn': 'strip_client_identity'},
    {'route_id': 'profile_save', 'action': 'profile_save', 'fn': 'require_auth'},
    {'route_id': 'profile_save', 'action': 'profile_save', 'fn': 'strip_client_identity'},
    {'route_id': 'profile_save', 'action': 'profile_save', 'fn': 'validate_profile_save'},
]


class AuthError(Exception):
    pass


class Unauthorized(AuthError):
    pass


_logic_cache = None


def _headers_from(obj):
    if isinstance(obj, dict):
        for k in ('headers', 'header', '_headers'):
            v = obj.get(k)
            if isinstance(v, dict):
                return v
        return {}
    return {}


def _cookies_from(obj):
    if isinstance(obj, dict):
        for k in ('cookies', 'cookie', '_cookies'):
            v = obj.get(k)
            if isinstance(v, dict):
                return v
            if isinstance(v, str):
                out = {}
                for part in v.split(';'):
                    if '=' in part:
                        kk, vv = part.split('=', 1)
                        out[kk.strip()] = vv.strip()
                return out
        return {}
    return {}


def _extract_token(inputs, transport=None):
    sources = []
    if isinstance(inputs, dict):
        sources.append(inputs)
        for k in ('body', 'query', 'params', 'data'):
            if isinstance(inputs.get(k), dict):
                sources.append(inputs.get(k))
    if isinstance(transport, dict):
        sources.append(transport)
        for k in ('body', 'query', 'params', 'data', 'request'):
            if isinstance(transport.get(k), dict):
                sources.append(transport.get(k))
    for src in (inputs, transport):
        hdrs = _headers_from(src)
        for hk in ('Authorization', 'authorization'):
            val = hdrs.get(hk)
            if isinstance(val, str) and val.strip():
                v = val.strip()
                if v[:7].lower() == 'bearer ':
                    return v[7:].strip()
                return v
    for src in sources:
        for k in ('authorization', 'Authorization'):
            val = src.get(k) if isinstance(src, dict) else None
            if isinstance(val, str) and val.strip():
                v = val.strip()
                if v[:7].lower() == 'bearer ':
                    return v[7:].strip()
                return v
    for src in (inputs, transport):
        cookies = _cookies_from(src)
        for k in ('token', 'access_token', 'auth_token'):
            val = cookies.get(k)
            if isinstance(val, str) and val.strip():
                return val.strip()
        if isinstance(src, dict):
            for k in ('cookie', 'cookies'):
                val = src.get(k)
                if isinstance(val, str) and val.strip():
                    for part in val.split(';'):
                        if '=' in part:
                            kk, vv = part.split('=', 1)
                            if kk.strip() in ('token', 'access_token', 'auth_token') and vv.strip():
                                return vv.strip()
    for src in sources:
        for k in ('token', 'access_token', 'auth_token', '_token'):
            val = src.get(k) if isinstance(src, dict) else None
            if isinstance(val, str) and val.strip():
                return val.strip()
            if val is not None and not isinstance(val, str):
                s = str(val).strip()
                if s:
                    return s
    return None


def _authorization_value(inputs, transport=None):
    for src in (inputs, transport):
        hdrs = _headers_from(src)
        for hk in ('Authorization', 'authorization'):
            val = hdrs.get(hk)
            if isinstance(val, str) and val.strip():
                return val.strip()
        if isinstance(src, dict):
            for k in ('authorization', 'Authorization'):
                val = src.get(k)
                if isinstance(val, str) and val.strip():
                    return val.strip()
    return None


def _merged_inputs(inputs):
    if not isinstance(inputs, dict):
        return {}
    merged = {}
    for k in ('body', 'query', 'params', 'data'):
        if isinstance(inputs.get(k), dict):
            merged.update(inputs.get(k))
    merged.update(inputs)
    return merged


def require_auth(inputs, transport):
    token = _extract_token(inputs, transport)
    if not token:
        raise AuthError('unauthorized')
    return (True, '')


def strip_client_identity(inputs, transport):
    return (True, '')


def validate_profile_save(inputs, transport):
    data = _merged_inputs(inputs)
    for field in ('first_name', 'last_name', 'nickname'):
        val = data.get(field)
        if not isinstance(val, str) or not val.strip():
            return (False, 'validation_error')
    age = data.get('age')
    if age is None or isinstance(age, bool) or not isinstance(age, int):
        return (False, 'validation_error')
    return (True, '')


def _determine_action(inputs, transport):
    action = None
    if isinstance(transport, dict):
        action = transport.get('action') or transport.get('route_id')
    elif transport is not None:
        action = getattr(transport, 'action', None) or getattr(transport, 'route_id', None)
    if not action and isinstance(inputs, dict):
        action = inputs.get('action') or inputs.get('_action') or inputs.get('route_id')
        if not action:
            for k in ('body', 'query', 'params', 'data'):
                sub = inputs.get(k)
                if isinstance(sub, dict) and (sub.get('action') or sub.get('route_id')):
                    action = sub.get('action') or sub.get('route_id')
                    break
    if isinstance(action, str) and action.strip() in ('profile_me', 'profile_save'):
        return action.strip()
    path = None
    if isinstance(transport, dict):
        path = transport.get('path')
    if not path and isinstance(inputs, dict):
        path = inputs.get('path')
    if isinstance(path, str):
        if '/api/profile/save' in path:
            return 'profile_save'
        if '/api/profile/me' in path:
            return 'profile_me'
    if isinstance(action, str) and action.strip():
        return action.strip()
    return 'profile_me'


def _load_logic():
    global _logic_cache
    if _logic_cache is not None:
        return _logic_cache
    try:
        import importlib.util
        base = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base, 'logic.py')
        spec = importlib.util.spec_from_file_location('profile_logic', path)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fn = getattr(mod, 'handle', None)
        _logic_cache = fn
        return fn
    except Exception:
        return None


def _call_logic(cleaned, transport, action):
    candidates = []
    if isinstance(transport, dict):
        for k in ('logic', 'logic_handle', 'handle_logic', 'call_logic'):
            v = transport.get(k)
            if callable(v):
                candidates.append(v)
            elif v is not None and hasattr(v, 'handle'):
                candidates.append(getattr(v, 'handle'))
    elif transport is not None:
        for k in ('logic', 'logic_handle', 'handle_logic', 'call_logic'):
            v = getattr(transport, k, None)
            if callable(v):
                candidates.append(v)
            elif v is not None and hasattr(v, 'handle'):
                candidates.append(getattr(v, 'handle'))
    fn = candidates[0] if candidates else _load_logic()
    if fn is None:
        raise AuthError('unauthorized')
    try:
        return fn(cleaned, transport)
    except AuthError:
        raise
    except TypeError:
        return fn(cleaned)


_ALLOWED_OUTPUT_KEYS = ('user_id', 'email', 'first_name', 'last_name', 'nickname', 'age', 'profile_filled')


def _sanitize_success(body):
    if not isinstance(body, dict):
        return {}
    out = {}
    for k in _ALLOWED_OUTPUT_KEYS:
        if k in body:
            out[k] = body.get(k)
    if out.get('user_id') is not None:
        try:
            out['user_id'] = int(out['user_id'])
        except Exception:
            pass
    if out.get('age') is not None:
        try:
            out['age'] = int(out['age'])
        except Exception:
            pass
    if 'profile_filled' in out and out.get('profile_filled') is not None:
        out['profile_filled'] = bool(out['profile_filled'])
    if out.get('email') is not None:
        out['email'] = str(out['email'])
    return out


def _map_result(result):
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
        status, body = result
        if isinstance(body, dict) and body.get('error'):
            try:
                st = int(body.get('status') or body.get('status_code') or status or 400)
            except Exception:
                st = 400
            if st == 401 or body.get('error') == 'unauthorized':
                st = 401
            else:
                st = 400
            return (st, {'error': body.get('error'), 'status': st, 'status_code': st})
        try:
            st = int(status)
        except Exception:
            st = 200
        if st == 200:
            return (200, _sanitize_success(body))
        return (st, body)
    if isinstance(result, dict) and result.get('error'):
        status = result.get('status') or result.get('status_code') or 400
        try:
            status = int(status)
        except Exception:
            status = 400
        if status == 401 or result.get('error') == 'unauthorized':
            status = 401
        else:
            status = 400
        return (status, {'error': result.get('error'), 'status': status, 'status_code': status})
    if isinstance(result, dict):
        return (200, _sanitize_success(result))
    return (200, _sanitize_success(result) if isinstance(result, dict) else {'result': result})


def handle(*args, **kwargs):
    inputs = {}
    transport = None
    if args:
        if len(args) == 1:
            inputs = args[0]
        elif len(args) >= 2:
            if isinstance(args[0], str) and isinstance(args[1], dict):
                inputs = dict(args[1])
                inputs.setdefault('action', args[0])
                transport = args[2] if len(args) > 2 else None
            else:
                inputs, transport = args[0], args[1]
    if 'inputs' in kwargs:
        inputs = kwargs.get('inputs')
    if 'transport' in kwargs:
        transport = kwargs.get('transport')
    if not isinstance(inputs, dict):
        inputs = {}
    action = _determine_action(inputs, transport)
    if action not in ('profile_me', 'profile_save'):
        return (400, {'error': 'validation_error', 'status': 400, 'status_code': 400})
    token = _extract_token(inputs, transport)
    if not token:
        return (401, {'error': 'unauthorized', 'status': 401, 'status_code': 401})
    authz = _authorization_value(inputs, transport)
    merged = _merged_inputs(inputs)
    if action == 'profile_save':
        ok, err = validate_profile_save(merged, transport)
        if not ok:
            return (400, {'error': 'validation_error', 'status': 400, 'status_code': 400})
        cleaned = {
            'action': 'profile_save',
            'token': token,
            'first_name': merged.get('first_name'),
            'last_name': merged.get('last_name'),
            'nickname': merged.get('nickname'),
            'age': merged.get('age'),
        }
    else:
        cleaned = {'action': 'profile_me', 'token': token}
    if authz:
        cleaned['authorization'] = authz
        cleaned['Authorization'] = authz
    for k in ('user_id', 'id', 'email'):
        cleaned.pop(k, None)
    try:
        result = _call_logic(cleaned, transport, action)
    except Exception as e:
        if type(e).__name__ in ('AuthError', 'Unauthorized') or 'unauthorized' in str(e).lower() or 'AuthError' in str(e):
            return (401, {'error': 'unauthorized', 'status': 401, 'status_code': 401})
        return (500, {'error': str(e)})
    return _map_result(result)
