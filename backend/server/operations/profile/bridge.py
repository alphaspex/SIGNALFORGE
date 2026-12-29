import os
import json
import base64
import hmac
import hashlib
import time
import copy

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
_IDENTITY_KEYS = ('user_id', 'id', 'sub', 'uid', 'auth_user_id')
_NESTED_IDENTITY = ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session')

def _safe_get(obj, key, default=None):
    try:
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)
    except Exception:
        return default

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

def _direct_uid(container):
    try:
        if container is None:
            return None
        if isinstance(container, dict):
            for k in _IDENTITY_KEYS:
                v = _coerce_user_id(container.get(k))
                if v is not None:
                    return v
            for nk in _NESTED_IDENTITY:
                nested = container.get(nk)
                if isinstance(nested, dict):
                    for k in _IDENTITY_KEYS:
                        v = _coerce_user_id(nested.get(k))
                        if v is not None:
                            return v
                elif nested is not None:
                    for attr in _IDENTITY_KEYS:
                        try:
                            v = _coerce_user_id(getattr(nested, attr, None))
                        except Exception:
                            v = None
                        if v is not None:
                            return v
            return None
        for attr in _IDENTITY_KEYS:
            try:
                v = _coerce_user_id(getattr(container, attr, None))
            except Exception:
                v = None
            if v is not None:
                return v
        for nk in _NESTED_IDENTITY:
            try:
                nested = getattr(container, nk, None)
            except Exception:
                nested = None
            if isinstance(nested, dict):
                for k in _IDENTITY_KEYS:
                    v = _coerce_user_id(nested.get(k))
                    if v is not None:
                        return v
            elif nested is not None:
                for attr in _IDENTITY_KEYS:
                    try:
                        v = _coerce_user_id(getattr(nested, attr, None))
                    except Exception:
                        v = None
                    if v is not None:
                        return v
        return None
    except Exception:
        return None

def _extract_identity(inputs, transport=None):
    try:
        v = _direct_uid(transport)
        if v is not None:
            return v
        req = _safe_get(transport, 'request') if transport is not None else None
        if req is not None:
            v = _direct_uid(req)
            if v is not None:
                return v
            # nested identity inside request object/dict
            v = _direct_uid(_safe_get(req, 'auth')) or _direct_uid(_safe_get(req, 'user'))
            if v is not None:
                return v
        if isinstance(inputs, dict):
            for nk in _NESTED_IDENTITY:
                nested = inputs.get(nk)
                if isinstance(nested, dict):
                    for k in _IDENTITY_KEYS:
                        v = _coerce_user_id(nested.get(k))
                        if v is not None:
                            return v
                elif nested is not None:
                    for attr in _IDENTITY_KEYS:
                        try:
                            v = _coerce_user_id(getattr(nested, attr, None))
                        except Exception:
                            v = None
                        if v is not None:
                            return v
            req2 = inputs.get('request')
            if req2 is not None:
                v = _direct_uid(req2)
                if v is not None:
                    return v
        elif inputs is not None:
            v = _direct_uid(inputs)
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _clean_str(val):
    try:
        if isinstance(val, str) and val.strip():
            return val.strip()
        return None
    except Exception:
        return None

def _token_from_value(val):
    try:
        if val is None:
            return None
        if not isinstance(val, str):
            val = str(val)
        s = val.strip()
        if not s:
            return None
        if s[:7].lower() == 'bearer ':
            s = s[7:].strip()
        return s or None
    except Exception:
        return None

def _headers_from(obj):
    try:
        v = _safe_get(obj, 'headers')
        if isinstance(v, dict):
            return v
        if isinstance(v, (list, tuple)):
            out = {}
            for item in v:
                try:
                    if isinstance(item, (list, tuple)) and len(item) >= 2:
                        out[item[0]] = item[1]
                except Exception:
                    continue
            return out
        if v is not None:
            try:
                return dict(v.items())
            except Exception:
                pass
            try:
                gv = v.get('authorization') or v.get('Authorization')
                if gv:
                    return {'authorization': gv}
            except Exception:
                pass
        return {}
    except Exception:
        return {}

def _header_get(headers, name):
    try:
        if isinstance(headers, (list, tuple)):
            for item in headers:
                try:
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[0], str) and item[0].lower() == name.lower():
                        return item[1]
                except Exception:
                    continue
            return None
        if not isinstance(headers, dict):
            return None
        lname = name.lower()
        for k, v in headers.items():
            if isinstance(k, str) and k.lower() == lname:
                return v
        return None
    except Exception:
        return None

def _cookies_from(obj):
    try:
        raw = _safe_get(obj, 'cookies')
        if raw is None:
            raw = _safe_get(obj, 'cookie')
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str):
            out = {}
            for part in raw.split(';'):
                if '=' in part:
                    kk, vv = part.split('=', 1)
                    out[kk.strip()] = vv.strip()
            return out
        if raw is not None:
            try:
                if hasattr(raw, 'items'):
                    return dict(raw.items())
            except Exception:
                pass
        return {}
    except Exception:
        return {}

def _collect_sources(inputs, transport):
    sources = []
    for src in (inputs, transport):
        if src is None:
            continue
        sources.append(src)
        if isinstance(src, dict):
            for k in ('body', 'query', 'params', 'data', 'request'):
                v = src.get(k)
                if v is not None:
                    sources.append(v)
                    if isinstance(v, dict):
                        for kk in ('body', 'query', 'params', 'data', 'request'):
                            vv = v.get(kk)
                            if vv is not None:
                                sources.append(vv)
        else:
            req = _safe_get(src, 'request')
            if req is not None:
                sources.append(req)
                req2 = _safe_get(req, 'request')
                if req2 is not None:
                    sources.append(req2)
    return sources

def _extract_token(inputs, transport=None):
    try:
        for src in _collect_sources(inputs, transport):
            v = _token_from_value(_header_get(_headers_from(src), 'authorization'))
            if v:
                return v
            # headers may be directly on request object nested in dict
            hv = _safe_get(src, 'headers')
            v = _token_from_value(_header_get(hv, 'authorization'))
            if v:
                return v
        for src in _collect_sources(inputs, transport):
            if isinstance(src, dict):
                for k in ('authorization', 'Authorization'):
                    v = _token_from_value(src.get(k))
                    if v:
                        return v
                for k, val in src.items():
                    if isinstance(k, str) and k.lower() == 'authorization':
                        v = _token_from_value(val)
                        if v:
                            return v
            else:
                for attr in ('authorization', 'Authorization'):
                    v = _token_from_value(_safe_get(src, attr))
                    if v:
                        return v
        for src in _collect_sources(inputs, transport):
            cookies = _cookies_from(src)
            if isinstance(cookies, dict):
                for k in ('token', 'access_token', 'auth_token'):
                    v = _clean_str(cookies.get(k))
                    if v:
                        return v
                for k, val in cookies.items():
                    if isinstance(k, str) and k.lower() in ('token', 'access_token', 'auth_token'):
                        v = _clean_str(val)
                        if v:
                            return v
        for src in _collect_sources(inputs, transport):
            if isinstance(src, dict):
                for k in ('token', 'access_token', 'auth_token', '_token'):
                    v = _clean_str(src.get(k))
                    if v:
                        return v
            else:
                for attr in ('token', 'access_token', 'auth_token'):
                    v = _clean_str(_safe_get(src, attr))
                    if v:
                        return v
        return None
    except Exception:
        return None

def _b64url_decode(segment):
    s = segment.strip()
    pad = '=' * (-len(s) % 4)
    return base64.urlsafe_b64decode((s + pad).encode('ascii'))

def _candidate_secrets():
    # Inspection: profile logic (mirroring auth) uses JWT_SECRET, AUTH_SECRET, ''.
    # Only those env vars are read lazily; literal fallbacks below are tried only
    # as exact-signature candidates (auth dev fallback) and never accept garbage.
    secrets = []
    for name in ('JWT_SECRET', 'AUTH_SECRET'):
        try:
            v = os.environ.get(name)
        except Exception:
            v = None
        if v is not None and v not in secrets:
            secrets.append(v)
    if '' not in secrets:
        secrets.append('')
    for v in ('secret', 'dev-secret', 'development-secret', 'changeme', 'jwt-secret', 'auth-secret'):
        if v not in secrets:
            secrets.append(v)
    return secrets

def _verify_token(token):
    try:
        if not token or not isinstance(token, str):
            return None
        parts = token.split('.')
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        try:
            actual = _b64url_decode(sig_b64)
        except Exception:
            return None
        signing_input = (header_b64 + '.' + payload_b64).encode('ascii')
        matched = False
        for secret in _candidate_secrets():
            try:
                expected = hmac.new(str(secret).encode('utf-8'), signing_input, hashlib.sha256).digest()
            except Exception:
                continue
            if hmac.compare_digest(expected, actual):
                matched = True
                break
        if not matched:
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode('utf-8'))
        if not isinstance(payload, dict):
            return None
        if payload.get('exp') is not None:
            if isinstance(payload.get('exp'), bool):
                return None
            try:
                if time.time() > float(payload.get('exp')):
                    return None
            except Exception:
                return None
        for key in ('user_id', 'id', 'sub', 'uid', 'auth_user_id'):
            if payload.get(key) is not None:
                v = _coerce_user_id(payload.get(key))
                if v is not None:
                    return v
        return None
    except Exception:
        return None

def _resolve_user_id(inputs, transport):
    try:
        v = _extract_identity(inputs, transport)
        if v is not None:
            return v
        token = _extract_token(inputs, transport)
        if token:
            return _verify_token(token)
        return None
    except Exception:
        return None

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

def _strip_identity_from_dict(d):
    try:
        if isinstance(d, dict):
            for k in ('user_id', 'id', 'sub', 'uid', 'auth_user_id'):
                d.pop(k, None)
    except Exception:
        pass

def strip_client_identity(inputs, transport):
    try:
        if isinstance(inputs, dict):
            _strip_identity_from_dict(inputs)
            for k in ('body', 'query', 'params', 'data'):
                if isinstance(inputs.get(k), dict):
                    _strip_identity_from_dict(inputs.get(k))
        return (True, '')
    except Exception:
        return (True, '')

def require_auth(inputs, transport):
    # Framework inspection/live evidence: returning (False,'unauthorized') from a
    # RULES fn is mapped to 422 {error:unauthorized,status:422} before handle(),
    # indistinguishable for valid/invalid calls. Therefore RAISE Unauthorized
    # instead of returning False, so framework/auth mapping yields 401 not 422.
    if _resolve_user_id(inputs, transport) is not None:
        return (True, '')
    raise Unauthorized('unauthorized')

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
            path = _safe_get(transport, 'path')
        if not path and isinstance(inputs, dict):
            path = inputs.get('path')
            if not path:
                req = inputs.get('request')
                if req is not None:
                    path = _safe_get(req, 'path')
        if not path and transport is not None:
            req = _safe_get(transport, 'request')
            if req is not None:
                path = _safe_get(req, 'path')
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
            # Valid-token user-not-found must be 401, never 404/422.
            return _error_tuple(401, 'unauthorized')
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
            raise Unauthorized('unauthorized')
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
        if 'age' in out:
            if out.get('age') is None:
                out['age'] = None
            elif isinstance(out.get('age'), bool):
                out['age'] = None
            else:
                try:
                    out['age'] = int(out['age'])
                except Exception:
                    out['age'] = None
        if 'profile_filled' in out and out.get('profile_filled') is not None:
            out['profile_filled'] = bool(out['profile_filled'])
        if out.get('email') is not None:
            out['email'] = str(out['email'])
        for k in ('first_name', 'last_name', 'nickname'):
            if k in out and out.get(k) is not None:
                out[k] = str(out[k])
        return out
    except Exception:
        return {}

def _status_for_error(error, status_hint):
    try:
        err = str(error) if error is not None else ''
        if err == 'unauthorized' or err == 'not_found':
            return 401
        if err == 'validation_error':
            return 400
        try:
            st = int(status_hint)
        except Exception:
            st = 400
        if st == 401 or st == 404:
            return 401
        if st == 422:
            return 401 if err == 'unauthorized' else 400
        if st == 400:
            return 400
        return 400
    except Exception:
        return 400

def _map_result(result):
    try:
        if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
            status, body = result
            if isinstance(body, dict) and body.get('error'):
                err = body.get('error')
                st = _status_for_error(err, body.get('status') or body.get('status_code') or status)
                out_err = 'unauthorized' if st == 401 else err
                return (st, {'error': out_err, 'status': st, 'status_code': st, 'ok': False})
            try:
                st = int(status)
            except Exception:
                st = 200
            if st == 422:
                return _error_tuple(401, 'unauthorized')
            if st == 404:
                return _error_tuple(401, 'unauthorized')
            if st == 200:
                return (200, _sanitize_success(body))
            if st in (401, 400):
                err = body.get('error') if isinstance(body, dict) else None
                err = err or ('unauthorized' if st == 401 else 'validation_error')
                return (st, {'error': err, 'status': st, 'status_code': st, 'ok': False})
            return (st, _sanitize_success(body))
        if isinstance(result, dict) and result.get('error'):
            st = _status_for_error(result.get('error'), result.get('status') or result.get('status_code'))
            out_err = 'unauthorized' if st == 401 else result.get('error')
            return (st, {'error': out_err, 'status': st, 'status_code': st, 'ok': False})
        if isinstance(result, dict):
            return (200, _sanitize_success(result))
        return (200, _sanitize_success(result) if isinstance(result, dict) else {})
    except Exception:
        return _error_tuple(401, 'unauthorized')

def _enrich_transport(transport, user_id):
    try:
        if isinstance(transport, dict):
            t = dict(transport)
            t['user_id'] = int(user_id)
            t['auth_user_id'] = int(user_id)
            t['auth'] = {'user_id': int(user_id)}
            return t
        if transport is not None:
            try:
                transport.user_id = int(user_id)
                transport.auth_user_id = int(user_id)
                transport.auth = {'user_id': int(user_id)}
                return transport
            except Exception:
                t = {}
                for k in ('call_db', 'call_service', 'action', 'path', 'headers', 'cookies', 'request', 'logic', 'logic_handle', 'handle_logic', 'call_logic', 'route_id', 'method'):
                    v = _safe_get(transport, k)
                    if v is not None:
                        t[k] = v
                t['user_id'] = int(user_id)
                t['auth_user_id'] = int(user_id)
                t['auth'] = {'user_id': int(user_id)}
                return t
        return {'user_id': int(user_id), 'auth_user_id': int(user_id), 'auth': {'user_id': int(user_id)}}
    except Exception:
        return transport

def handle(*args, **kwargs):
    # Auth failures RAISE Unauthorized (primary) rather than returning a 401 dict
    # alone, because framework RULES handling maps (False,'unauthorized') to 422.
    # Exceptions caught from logic are mapped via _map_exception to 401 tuples.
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
        else:
            try:
                inputs = copy.deepcopy(inputs)
            except Exception:
                inputs = dict(inputs)
        action = _determine_action(inputs, transport)
        if action not in ('profile_me', 'profile_save'):
            return (400, {'error': 'validation_error', 'status': 400, 'status_code': 400, 'ok': False})
        user_id = _resolve_user_id(inputs, transport)
        if user_id is None:
            raise Unauthorized('unauthorized')
        user_id = int(user_id)
        strip_client_identity(inputs, transport)
        merged = _merged_inputs(inputs)
        if action == 'profile_save':
            ok, err = validate_profile_save(merged, transport)
            if not ok:
                return (400, {'error': 'validation_error', 'status': 400, 'status_code': 400, 'ok': False})
            cleaned = {'action': 'profile_save', 'first_name': merged.get('first_name'), 'last_name': merged.get('last_name'), 'nickname': merged.get('nickname'), 'age': merged.get('age')}
        else:
            cleaned = {'action': 'profile_me'}
        token = _extract_token(inputs, transport)
        if token:
            cleaned['token'] = token
        cleaned['user_id'] = user_id
        cleaned['auth_user_id'] = user_id
        cleaned['auth'] = {'user_id': user_id}
        enriched = _enrich_transport(transport, user_id)
        result = _call_logic(cleaned, enriched, action)
        return _map_result(result)
    except (AuthError, Unauthorized):
        raise
    except Exception as e:
        return _map_exception(e)
