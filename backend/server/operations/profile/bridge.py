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


def _safe_get(obj, key, default=None):
    try:
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)
    except Exception:
        return default


def _headers_from(obj):
    try:
        if isinstance(obj, dict):
            for k in ('headers', 'header', '_headers'):
                v = obj.get(k)
                if isinstance(v, dict):
                    return v
                if v is not None:
                    try:
                        h = getattr(v, 'items', None)
                        if callable(h):
                            return dict(h())
                    except Exception:
                        pass
            return {}
        if obj is not None:
            v = getattr(obj, 'headers', None)
            if isinstance(v, dict):
                return v
            if v is not None:
                try:
                    return dict(v.items())
                except Exception:
                    return {}
        return {}
    except Exception:
        return {}


def _header_get(headers, name):
    try:
        if not isinstance(headers, dict):
            return None
        lname = name.lower()
        for k, v in headers.items():
            try:
                if isinstance(k, str) and k.lower() == lname:
                    return v
            except Exception:
                continue
        return None
    except Exception:
        return None


def _cookies_from(obj):
    try:
        raw = None
        if isinstance(obj, dict):
            for k in ('cookies', 'cookie', '_cookies'):
                if k in obj:
                    raw = obj.get(k)
                    break
        elif obj is not None:
            raw = getattr(obj, 'cookies', None) or getattr(obj, 'cookie', None)
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str):
            out = {}
            for part in raw.split(';'):
                if '=' in part:
                    kk, vv = part.split('=', 1)
                    out[kk.strip()] = vv.strip()
            return out
        return {}
    except Exception:
        return {}


def _clean_str(val):
    try:
        if isinstance(val, str) and val.strip():
            return val.strip()
        return None
    except Exception:
        return None


def _token_from_value(val):
    try:
        s = _clean_str(val)
        if not s:
            return None
        if s[:7].lower() == 'bearer ':
            s = s[7:].strip()
        return s or None
    except Exception:
        return None


def _collect_sources(inputs, transport):
    sources = []
    try:
        for src in (inputs, transport):
            if isinstance(src, dict):
                sources.append(src)
                for k in ('body', 'query', 'params', 'data', 'request'):
                    v = src.get(k)
                    if isinstance(v, dict):
                        sources.append(v)
                    elif v is not None and k == 'request':
                        sources.append(v)
            elif src is not None:
                sources.append(src)
                try:
                    req = getattr(src, 'request', None)
                except Exception:
                    req = None
                if req is not None:
                    sources.append(req)
    except Exception:
        pass
    return sources


def _extract_token(inputs, transport=None):
    try:
        # headers case-insensitive from inputs/transport and nested request
        for src in _collect_sources(inputs, transport):
            hdrs = _headers_from(src)
            v = _token_from_value(_header_get(hdrs, 'authorization'))
            if v:
                return v
            # object-style headers attr on nested request objects handled via _headers_from
        for src in _collect_sources(inputs, transport):
            if isinstance(src, dict):
                for k in ('authorization', 'Authorization'):
                    v = _token_from_value(src.get(k))
                    if v:
                        return v
            else:
                for attr in ('authorization', 'Authorization'):
                    try:
                        v = _token_from_value(getattr(src, attr, None))
                    except Exception:
                        v = None
                    if v:
                        return v
        for src in _collect_sources(inputs, transport):
            cookies = _cookies_from(src)
            for k in ('token', 'access_token', 'auth_token'):
                v = _clean_str(cookies.get(k)) if isinstance(cookies, dict) else None
                if v:
                    return v
            if isinstance(src, dict):
                for k in ('cookie', 'cookies'):
                    val = src.get(k)
                    if isinstance(val, str) and val.strip():
                        for part in val.split(';'):
                            if '=' in part:
                                kk, vv = part.split('=', 1)
                                if kk.strip() in ('token', 'access_token', 'auth_token') and vv.strip():
                                    return vv.strip()
        for src in _collect_sources(inputs, transport):
            if isinstance(src, dict):
                for k in ('token', 'access_token', 'auth_token', '_token'):
                    val = src.get(k)
                    v = _clean_str(val)
                    if v:
                        return v
                    if val is not None and not isinstance(val, str):
                        try:
                            s = str(val).strip()
                        except Exception:
                            s = ''
                        if s:
                            return s
            else:
                for attr in ('token', 'access_token', 'auth_token'):
                    try:
                        v = _clean_str(getattr(src, attr, None))
                    except Exception:
                        v = None
                    if v:
                        return v
        return None
    except Exception:
        return None


def _authorization_value(inputs, transport=None):
    try:
        for src in _collect_sources(inputs, transport):
            hdrs = _headers_from(src)
            v = _clean_str(_header_get(hdrs, 'authorization'))
            if v:
                return v
            if isinstance(src, dict):
                for k in ('authorization', 'Authorization'):
                    v = _clean_str(src.get(k))
                    if v:
                        return v
        return None
    except Exception:
        return None


def _coerce_user_id(raw):
    try:
        if raw is None or isinstance(raw, bool):
            return None
        if isinstance(raw, int):
            return raw
        if isinstance(raw, float):
            return int(raw) if raw.is_integer() else None
        if isinstance(raw, str):
            s = raw.strip()
            if not s:
                return None
            try:
                return int(s)
            except Exception:
                try:
                    f = float(s)
                except Exception:
                    return None
                return int(f) if f.is_integer() else None
        return None
    except Exception:
        return None


def _uid_from_dict(d):
    try:
        if isinstance(d, dict):
            for k in ('user_id', 'id', 'sub', 'uid'):
                if k in d and d.get(k) is not None:
                    v = _coerce_user_id(d.get(k))
                    if v is not None:
                        return v
            return None
        if d is not None:
            for attr in ('user_id', 'id', 'sub', 'uid'):
                try:
                    v = _coerce_user_id(getattr(d, attr, None))
                except Exception:
                    v = None
                if v is not None:
                    return v
        return None
    except Exception:
        return None


def _extract_identity(inputs, transport=None):
    try:
        # trusted transport identity only (not client body top-level)
        try:
            if isinstance(transport, dict):
                v = _uid_from_dict(transport)
                if v is not None:
                    return v
                for nk in ('user', 'auth', 'auth_user', 'session', 'identity'):
                    v = _uid_from_dict(transport.get(nk))
                    if v is not None:
                        return v
                req = transport.get('request')
                if req is not None:
                    v = _uid_from_dict(req)
                    if v is not None:
                        return v
                    for nk in ('user', 'auth', 'auth_user', 'session', 'identity'):
                        v = _uid_from_dict(_safe_get(req, nk))
                        if v is not None:
                            return v
            elif transport is not None:
                v = _uid_from_dict(transport)
                if v is not None:
                    return v
                for nk in ('user', 'auth', 'auth_user', 'session', 'identity', 'request'):
                    try:
                        nested = getattr(transport, nk, None)
                    except Exception:
                        nested = None
                    v = _uid_from_dict(nested)
                    if v is not None:
                        return v
        except Exception:
            pass
        # framework-injected nested identity in inputs (auth/user/session), not raw client user_id
        try:
            if isinstance(inputs, dict):
                for nk in ('auth', 'user', 'session', 'auth_user', 'identity'):
                    v = _uid_from_dict(inputs.get(nk))
                    if v is not None:
                        return v
        except Exception:
            pass
        return None
    except Exception:
        return None


def _has_credential(inputs, transport):
    try:
        if _extract_token(inputs, transport):
            return True
        if _extract_identity(inputs, transport) is not None:
            return True
        return False
    except Exception:
        return False


def _merged_inputs(inputs):
    try:
        if not isinstance(inputs, dict):
            return {}
        merged = {}
        for k in ('body', 'query', 'params', 'data'):
            if isinstance(inputs.get(k), dict):
                merged.update(inputs.get(k))
        merged.update(inputs)
        return merged
    except Exception:
        return {}


def require_auth(inputs, transport):
    try:
        if _has_credential(inputs, transport):
            return (True, '')
        return (False, 'unauthorized')
    except Exception:
        return (False, 'unauthorized')


def strip_client_identity(inputs, transport):
    try:
        return (True, '')
    except Exception:
        return (True, '')


def validate_profile_save(inputs, transport):
    try:
        data = _merged_inputs(inputs)
        for field in ('first_name', 'last_name', 'nickname'):
            val = data.get(field)
            if not isinstance(val, str) or not val.strip():
                return (False, 'validation_error')
        age = data.get('age')
        if age is None or isinstance(age, bool) or not isinstance(age, int):
            return (False, 'validation_error')
        return (True, '')
    except Exception:
        return (False, 'validation_error')


def _determine_action(inputs, transport):
    try:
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
        elif transport is not None:
            try:
                path = getattr(transport, 'path', None)
            except Exception:
                path = None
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
    except Exception:
        return 'profile_me'


def _load_logic():
    global _logic_cache
    try:
        if _logic_cache is not None:
            return _logic_cache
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


def _error_tuple(status, error):
    return (status, {'error': error, 'status': status, 'status_code': status, 'ok': False})


def _map_exception(e):
    try:
        name = type(e).__name__ if e is not None else ''
        msg = str(e).lower() if e is not None else ''
        if name in ('AuthError', 'Unauthorized') or 'unauthorized' in msg or 'autherror' in msg or 'invalid credentials' in msg:
            return _error_tuple(401, 'unauthorized')
        if 'validation_error' in msg or 'validation' in msg:
            return _error_tuple(400, 'validation_error')
        if 'not_found' in msg or 'not found' in msg:
            return _error_tuple(404, 'not_found')
        return _error_tuple(401, 'unauthorized')
    except Exception:
        return _error_tuple(401, 'unauthorized')


def _call_logic(cleaned, transport, action):
    try:
        candidates = []
        try:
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
        except Exception:
            candidates = []
        fn = candidates[0] if candidates else _load_logic()
        if fn is None:
            return _error_tuple(401, 'unauthorized')
        try:
            return fn(cleaned, transport)
        except TypeError:
            try:
                return fn(cleaned)
            except Exception as e:
                return _map_exception(e)
        except Exception as e:
            return _map_exception(e)
    except Exception as e:
        return _map_exception(e)


_ALLOWED_OUTPUT_KEYS = ('user_id', 'email', 'first_name', 'last_name', 'nickname', 'age', 'profile_filled')


def _sanitize_success(body):
    try:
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
                if isinstance(out['age'], bool):
                    out['age'] = None
                else:
                    out['age'] = int(out['age'])
            except Exception:
                pass
        if 'profile_filled' in out and out.get('profile_filled') is not None:
            out['profile_filled'] = bool(out['profile_filled'])
        if out.get('email') is not None:
            out['email'] = str(out['email'])
        return out
    except Exception:
        return {}


def _status_for_error(error, status_hint):
    try:
        err = str(error) if error is not None else ''
        if err == 'unauthorized' or status_hint == 401:
            return 401
        if err == 'not_found' or status_hint == 404:
            return 404
        if err == 'validation_error' or status_hint == 400:
            return 400
        try:
            st = int(status_hint)
        except Exception:
            st = 400
        if st in (401, 400, 404):
            return st
        return 400
    except Exception:
        return 400


def _map_result(result):
    try:
        if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
            status, body = result
            if isinstance(body, dict) and body.get('error'):
                st = _status_for_error(body.get('error'), body.get('status') or body.get('status_code') or status)
                return (st, {'error': body.get('error'), 'status': st, 'status_code': st, 'ok': False})
            try:
                st = int(status)
            except Exception:
                st = 200
            if st == 200:
                return (200, _sanitize_success(body))
            if st in (401, 400, 404):
                err = body.get('error') if isinstance(body, dict) else None
                err = err or ('unauthorized' if st == 401 else 'validation_error' if st == 400 else 'not_found')
                return (st, {'error': err, 'status': st, 'status_code': st, 'ok': False})
            return (st, _sanitize_success(body))
        if isinstance(result, dict) and result.get('error'):
            st = _status_for_error(result.get('error'), result.get('status') or result.get('status_code'))
            return (st, {'error': result.get('error'), 'status': st, 'status_code': st, 'ok': False})
        if isinstance(result, dict):
            return (200, _sanitize_success(result))
        return (200, _sanitize_success(result) if isinstance(result, dict) else {})
    except Exception:
        return _error_tuple(401, 'unauthorized')


def handle(*args, **kwargs):
    try:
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
            return (400, {'error': 'validation_error', 'status': 400, 'status_code': 400, 'ok': False})
        token = None
        identity = None
        try:
            token = _extract_token(inputs, transport)
        except Exception:
            token = None
        try:
            identity = _extract_identity(inputs, transport)
        except Exception:
            identity = None
        if not token and identity is None:
            return (401, {'error': 'unauthorized', 'status': 401, 'status_code': 401, 'ok': False})
        authz = _authorization_value(inputs, transport)
        merged = _merged_inputs(inputs)
        if action == 'profile_save':
            try:
                ok, err = validate_profile_save(merged, transport)
            except Exception:
                ok, err = (False, 'validation_error')
            if not ok:
                return (400, {'error': 'validation_error', 'status': 400, 'status_code': 400, 'ok': False})
            cleaned = {'action': 'profile_save', 'first_name': merged.get('first_name'), 'last_name': merged.get('last_name'), 'nickname': merged.get('nickname'), 'age': merged.get('age')}
        else:
            cleaned = {'action': 'profile_me'}
        if token:
            cleaned['token'] = token
        if authz:
            cleaned['authorization'] = authz
            cleaned['Authorization'] = authz
        if identity is not None:
            cleaned['user_id'] = identity
        for k in ('id', 'email'):
            cleaned.pop(k, None)
        result = _call_logic(cleaned, transport, action)
        return _map_result(result)
    except Exception as e:
        return _map_exception(e)
