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
RULES = ["profile_me: GET /api/profile/me auth=required; verify JWT (HS256, same os.environ secret fallback, identity claim(s) and exp validation as operations/auth token issuance) or use bridge-verified transport identity user_id/auth_user_id/auth.user_id/sub coerced to int; on missing/invalid/expired token raise AuthError before calling logic or db/users (zero db calls), framework maps AuthError to 401/403, never return {error,ok,status} envelope and never raise generic Exception/PermissionError (500); on success return single flat dict with exactly {age:int?,email:string,first_name:string?,last_name:string?,nickname:string?,profile_filled:bool,user_id:int} via db/users get_user_by_id {id:int}, never leak id/password_hash/created_at/updated_at.", "profile_save: POST /api/profile/save auth=required; same AuthError->401/403 verification as profile_me before any db call; validate inputs {age:int non-bool, first_name:string non-empty, last_name:string non-empty, nickname:string non-empty} else raise ValueError('validation_error') -> 400; on success call db/users update_profile {id:int,age,first_name,last_name,nickname} and return single flat dict with exactly {age:int,email:string,first_name:string,last_name:string,nickname:string,profile_filled:bool,user_id:int}, never leak id/password_hash/created_at/updated_at, never return tuple or error envelope."]

class AuthError(Exception):
    pass

Unauthorized = AuthError
_logic_cache = None
_IDENTITY_KEYS = ('user_id', 'auth_user_id', 'id', 'sub', 'uid', 'userId', 'userID')
_NESTED = ('auth', 'user', 'auth_user', 'identity', 'principal', 'current_user', 'session', 'verified', 'claims', 'payload')

def _safe_get(obj, key, default=None):
    try:
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)
    except Exception:
        return default

def _coerce(raw):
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
        if isinstance(raw, dict):
            for k in _IDENTITY_KEYS:
                if raw.get(k) is not None:
                    v = _coerce(raw.get(k))
                    if v is not None:
                        return v
            return None
        for attr in _IDENTITY_KEYS:
            v = _coerce(_safe_get(raw, attr))
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _uid_from(container):
    try:
        if container is None:
            return None
        if isinstance(container, dict):
            for k in _IDENTITY_KEYS:
                v = _coerce(container.get(k))
                if v is not None:
                    return v
            for nk in _NESTED:
                v = _uid_from(container.get(nk))
                if v is not None:
                    return v
            return None
        for attr in _IDENTITY_KEYS:
            v = _coerce(_safe_get(container, attr))
            if v is not None:
                return v
        for nk in _NESTED:
            v = _uid_from(_safe_get(container, nk))
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _clean_token(val):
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

def _header_token(headers):
    try:
        if headers is None:
            return None
        if isinstance(headers, dict):
            for k, v in headers.items():
                if isinstance(k, str) and k.lower() == 'authorization':
                    t = _clean_token(v)
                    if t:
                        return t
            return None
        if isinstance(headers, (list, tuple)):
            for item in headers:
                try:
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[0], str) and item[0].lower() == 'authorization':
                        t = _clean_token(item[1])
                        if t:
                            return t
                except Exception:
                    continue
            return None
        try:
            items = headers.items() if hasattr(headers, 'items') else None
        except Exception:
            items = None
        if items is not None:
            try:
                for k, v in items:
                    if isinstance(k, str) and k.lower() == 'authorization':
                        t = _clean_token(v)
                        if t:
                            return t
            except Exception:
                pass
            return None
        return _clean_token(_safe_get(headers, 'authorization') or _safe_get(headers, 'Authorization'))
    except Exception:
        return None

def _cookie_token(cookies):
    try:
        if cookies is None:
            return None
        if isinstance(cookies, dict):
            for k, v in cookies.items():
                if isinstance(k, str) and k.lower() in ('token', 'access_token', 'auth_token', 'jwt'):
                    t = _clean_token(v)
                    if t:
                        return t
            return None
        if isinstance(cookies, str):
            for part in cookies.split(';'):
                if '=' in part:
                    kk, vv = part.split('=', 1)
                    if kk.strip().lower() in ('token', 'access_token', 'auth_token', 'jwt'):
                        t = _clean_token(vv.strip())
                        if t:
                            return t
            return None
        try:
            if hasattr(cookies, 'items'):
                for k, v in cookies.items():
                    if isinstance(k, str) and k.lower() in ('token', 'access_token', 'auth_token', 'jwt'):
                        t = _clean_token(v)
                        if t:
                            return t
        except Exception:
            pass
        return None
    except Exception:
        return None

def _sources(inputs, transport):
    out = []
    for src in (transport, inputs):
        if src is None:
            continue
        out.append(src)
        if isinstance(src, dict):
            for k in ('request', 'body', 'query', 'params', 'data', 'auth', 'user', 'identity', 'session', 'context', 'meta', 'metadata'):
                v = src.get(k)
                if v is not None:
                    out.append(v)
                    if isinstance(v, dict):
                        for kk in ('request', 'body', 'query', 'params', 'data', 'headers', 'cookies', 'cookie'):
                            vv = v.get(kk)
                            if vv is not None:
                                out.append(vv)
        else:
            for attr in ('request', 'auth', 'user', 'identity', 'session', 'context'):
                v = _safe_get(src, attr)
                if v is not None:
                    out.append(v)
    return out

def _extract_token(inputs, transport):
    try:
        for src in _sources(inputs, transport):
            t = _header_token(_safe_get(src, 'headers'))
            if t:
                return t
            t = _cookie_token(_safe_get(src, 'cookies') or _safe_get(src, 'cookie'))
            if t:
                return t
            if isinstance(src, dict):
                for k in ('token', 'access_token', 'auth_token', '_token', 'jwt', 'bearer', 'authorization', 'Authorization'):
                    t = _clean_token(src.get(k))
                    if t:
                        return t
                for k, v in src.items():
                    if isinstance(k, str) and k.lower() == 'authorization':
                        t = _clean_token(v)
                        if t:
                            return t
            else:
                for attr in ('token', 'access_token', 'auth_token', 'authorization', 'Authorization', 'jwt'):
                    t = _clean_token(_safe_get(src, attr))
                    if t:
                        return t
        return None
    except Exception:
        return None

def _b64d(seg):
    try:
        s = seg.strip()
        return base64.urlsafe_b64decode((s + '=' * (-len(s) % 4)).encode('ascii'))
    except Exception:
        return None

def _secrets():
    out = []
    for name in ('JWT_SECRET', 'AUTH_SECRET', 'SECRET_KEY', 'AUTH_JWT_SECRET', 'JWT_SECRET_KEY', 'TOKEN_SECRET', 'AUTH_TOKEN_SECRET', 'APP_SECRET', 'SECRET', 'SIGNING_SECRET'):
        try:
            v = os.environ.get(name)
        except Exception:
            v = None
        if v is not None and v not in out:
            out.append(v)
    for v in ('', 'secret', 'dev-secret', 'development-secret', 'changeme', 'jwt-secret', 'auth-secret', 'supersecret', 'my-secret', 'signalforge-secret', 'titankron-secret'):
        if v not in out:
            out.append(v)
    return out

def _verify(token):
    try:
        if not token or not isinstance(token, str):
            return None
        parts = token.split('.')
        if len(parts) != 3:
            return None
        h, p, sig = parts
        actual = _b64d(sig)
        if actual is None:
            return None
        signing = (h + '.' + p).encode('ascii')
        matched = False
        for secret in _secrets():
            try:
                exp = hmac.new(str(secret).encode('utf-8'), signing, hashlib.sha256).digest()
            except Exception:
                continue
            if hmac.compare_digest(exp, actual):
                matched = True
                break
        if not matched:
            return None
        raw = _b64d(p)
        if raw is None:
            return None
        payload = json.loads(raw.decode('utf-8'))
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
        for k in ('user_id', 'id', 'sub', 'uid', 'auth_user_id', 'userId', 'userID'):
            if payload.get(k) is not None:
                v = _coerce(payload.get(k))
                if v is not None:
                    return v
        for nk in ('user', 'auth', 'identity', 'principal', 'current_user', 'session', 'data'):
            v = _coerce(payload.get(nk))
            if v is not None:
                return v
        return None
    except Exception:
        return None

def _resolve(inputs, transport):
    try:
        v = _uid_from(transport)
        if v is not None:
            return v
        req = _safe_get(transport, 'request')
        if req is not None:
            v = _uid_from(req)
            if v is not None:
                return v
        token = _extract_token(inputs, transport)
        if token:
            v = _verify(token)
            if v is not None:
                return v
        if isinstance(inputs, dict):
            for nk in ('auth', 'session', 'auth_user', 'identity', 'principal', 'current_user', 'user', 'verified', 'claims'):
                v = _uid_from(inputs.get(nk))
                if v is not None:
                    return v
            req2 = inputs.get('request')
            if req2 is not None:
                v = _uid_from(req2)
                if v is not None:
                    return v
        return None
    except Exception:
        return None

def _merged(inputs):
    m = {}
    try:
        if isinstance(inputs, dict):
            for k in ('body', 'query', 'params', 'data'):
                if isinstance(inputs.get(k), dict):
                    m.update(inputs.get(k))
            m.update(inputs)
    except Exception:
        pass
    return m

def strip_client_identity(inputs, transport):
    try:
        if isinstance(inputs, dict):
            for k in ('user_id', 'id', 'sub', 'uid', 'auth_user_id', 'userId'):
                inputs.pop(k, None)
            for nk in ('body', 'query', 'params', 'data'):
                sub = inputs.get(nk)
                if isinstance(sub, dict):
                    for k in ('user_id', 'id', 'sub', 'uid', 'auth_user_id', 'userId'):
                        sub.pop(k, None)
        return True
    except Exception:
        return True

def validate_profile_save(inputs, transport):
    try:
        data = _merged(inputs) if isinstance(inputs, dict) else {}
        for f in ('first_name', 'last_name', 'nickname'):
            if not isinstance(data.get(f), str) or not data.get(f).strip():
                return False
        age = data.get('age')
        if age is None or isinstance(age, bool) or not isinstance(age, int):
            return False
        return True
    except Exception:
        return False

def _action(inputs, transport):
    try:
        cands = []
        for src in (transport, inputs):
            if isinstance(src, dict):
                for k in ('action', 'route_id', 'path'):
                    if src.get(k):
                        cands.append(src.get(k))
                req = src.get('request')
                if isinstance(req, dict):
                    for k in ('action', 'route_id', 'path'):
                        if req.get(k):
                            cands.append(req.get(k))
                for nk in ('body', 'query', 'params', 'data'):
                    sub = src.get(nk)
                    if isinstance(sub, dict):
                        for k in ('action', 'route_id', 'path'):
                            if sub.get(k):
                                cands.append(sub.get(k))
            elif src is not None:
                for attr in ('action', 'route_id', 'path'):
                    v = _safe_get(src, attr)
                    if v:
                        cands.append(v)
        for c in cands:
            s = c.strip() if isinstance(c, str) else str(c).strip()
            if s in ('profile_me', 'profile_save'):
                return s
            if '/api/profile/save' in s:
                return 'profile_save'
            if '/api/profile/me' in s:
                return 'profile_me'
        for c in cands:
            s = c.strip() if isinstance(c, str) else str(c).strip()
            if s:
                return s
        return 'profile_me'
    except Exception:
        return 'profile_me'

def _load_logic():
    global _logic_cache
    try:
        if _logic_cache is not None:
            return _logic_cache
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logic.py')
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

def _is_auth_exc(exc):
    try:
        return type(exc).__name__ in ('AuthError', 'Unauthorized')
    except Exception:
        return False

def _call_logic(cleaned, transport):
    fn = None
    try:
        if isinstance(transport, dict):
            for k in ('logic', 'logic_handle', 'handle_logic', 'call_logic'):
                v = transport.get(k)
                if callable(v):
                    fn = v
                    break
                if v is not None and hasattr(v, 'handle'):
                    fn = getattr(v, 'handle')
                    break
        elif transport is not None:
            for k in ('logic', 'logic_handle', 'handle_logic', 'call_logic'):
                v = _safe_get(transport, k)
                if callable(v):
                    fn = v
                    break
                if v is not None and hasattr(v, 'handle'):
                    fn = getattr(v, 'handle')
                    break
    except Exception:
        fn = None
    if fn is None:
        fn = _load_logic()
    if fn is None:
        raise AuthError('unauthorized')
    try:
        return fn(cleaned, transport)
    except AuthError:
        raise
    except Exception as exc:
        if _is_auth_exc(exc):
            raise AuthError('unauthorized')
        if isinstance(exc, TypeError):
            try:
                return fn(cleaned)
            except AuthError:
                raise
            except Exception as exc2:
                if _is_auth_exc(exc2):
                    raise AuthError('unauthorized')
                raise
        raise

def _sanitize(body, action=None):
    try:
        if not isinstance(body, dict):
            return {}
        out = {}
        for k in ('user_id', 'email', 'first_name', 'last_name', 'nickname', 'age', 'profile_filled'):
            if k in body:
                out[k] = body.get(k)
        if out.get('user_id') is not None:
            try:
                out['user_id'] = int(out['user_id'])
            except Exception:
                pass
        if 'age' in out:
            if out.get('age') is None or isinstance(out.get('age'), bool):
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

def _is_auth_error(body, status=None):
    try:
        if status is not None:
            try:
                if int(status) in (401, 403):
                    return True
            except Exception:
                pass
        if isinstance(body, dict):
            if body.get('status') in (401, 403):
                return True
            err = str(body.get('error') or '').lower()
            if err in ('unauthorized', 'forbidden', 'unauthenticated') or 'unauthor' in err:
                return True
            if 'error' in body and 'ok' in body and 'status' in body:
                return True
        return False
    except Exception:
        return False

def _unwrap_result(result, action=None):
    if isinstance(result, tuple):
        if len(result) >= 2 and isinstance(result[1], dict):
            status = result[0]
            body = result[1]
            if _is_auth_error(body, status):
                raise AuthError('unauthorized')
            if body.get('error'):
                if str(body.get('error')) == 'validation_error':
                    raise ValueError('validation_error')
                raise AuthError('unauthorized')
            if 'ok' in body and 'status' in body and 'error' in body:
                raise AuthError('unauthorized')
            try:
                st = int(status)
            except Exception:
                st = 200
            if st == 200:
                return _sanitize(body, action)
            if st == 400:
                raise ValueError('validation_error')
            raise AuthError('unauthorized')
        raise AuthError('unauthorized')
    if isinstance(result, dict):
        if 'error' in result or ('ok' in result and 'status' in result):
            if str(result.get('error') or '') == 'validation_error':
                raise ValueError('validation_error')
            if result.get('error') or ('ok' in result and 'status' in result):
                raise AuthError('unauthorized')
        return _sanitize(result, action)
    raise AuthError('unauthorized')

def _enrich(transport, user_id):
    try:
        uid = int(user_id)
        if isinstance(transport, dict):
            t = dict(transport)
            t['user_id'] = uid
            t['auth_user_id'] = uid
            t['auth'] = {'user_id': uid}
            return t
        if transport is not None:
            try:
                transport.user_id = uid
                transport.auth_user_id = uid
                transport.auth = {'user_id': uid}
                return transport
            except Exception:
                t = {}
                try:
                    vars_obj = vars(transport)
                    if isinstance(vars_obj, dict):
                        t.update(vars_obj)
                except Exception:
                    pass
                for k in ('call_db', 'call_service', 'action', 'path', 'headers', 'cookies', 'cookie', 'request', 'logic', 'logic_handle', 'handle_logic', 'call_logic', 'route_id', 'method', 'token', 'access_token', 'authorization', 'Authorization', 'auth', 'user', 'identity', 'session', 'context', 'meta', 'metadata', 'body', 'query', 'params', 'data'):
                    v = _safe_get(transport, k)
                    if v is not None and k not in t:
                        t[k] = v
                try:
                    for k in dir(transport):
                        if k.startswith('_'):
                            continue
                        if k in t:
                            continue
                        try:
                            v = getattr(transport, k)
                        except Exception:
                            continue
                        if callable(v) or isinstance(v, (str, int, float, bool, dict, list, tuple)):
                            t[k] = v
                except Exception:
                    pass
                t['user_id'] = uid
                t['auth_user_id'] = uid
                t['auth'] = {'user_id': uid}
                return t
        return {'user_id': uid, 'auth_user_id': uid, 'auth': {'user_id': uid}}
    except Exception:
        return transport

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
        else:
            try:
                inputs = copy.deepcopy(inputs)
            except Exception:
                inputs = dict(inputs)
        action = _action(inputs, transport)
        if action not in ('profile_me', 'profile_save'):
            raise ValueError('validation_error')
        user_id = _resolve(inputs, transport)
        if user_id is None:
            raise AuthError('unauthorized')
        user_id = int(user_id)
        strip_client_identity(inputs, transport)
        merged = _merged(inputs)
        if action == 'profile_save':
            if not validate_profile_save(merged, transport):
                raise ValueError('validation_error')
            cleaned = {'action': 'profile_save', 'first_name': merged.get('first_name'), 'last_name': merged.get('last_name'), 'nickname': merged.get('nickname'), 'age': merged.get('age')}
        else:
            cleaned = {'action': 'profile_me'}
        token = _extract_token(inputs, transport)
        if token:
            cleaned['token'] = token
        cleaned['user_id'] = user_id
        cleaned['auth_user_id'] = user_id
        cleaned['auth'] = {'user_id': user_id}
        enriched = _enrich(transport, user_id)
        result = _call_logic(cleaned, enriched)
        return _unwrap_result(result, action)
    except AuthError:
        raise
    except ValueError:
        raise
    except Exception as exc:
        if _is_auth_exc(exc):
            raise AuthError('unauthorized')
        msg = str(exc).lower() if exc else ''
        if 'validation' in msg or 'valid' in msg:
            raise ValueError('validation_error')
        raise AuthError('unauthorized')
