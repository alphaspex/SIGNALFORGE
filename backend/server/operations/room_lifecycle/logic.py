import os
import secrets
import time
from datetime import datetime, timezone

ROUTES = {
    "health": "health",
    "create_room": "create_room",
    "join_room": "join_room",
    "get_room_state": "get_room_state",
    "change_phase": "change_phase",
    "close_room": "close_room",
}
OUTBOUND_BRIDGES = ['db/rooms', 'db/participants', 'db/items', 'db/bids', 'db/votes', 'db/audit_events', 'db/finalizations']
ALLOWED_CALLERS = []
RULES = {
    "validation": {
        "strict_types": True,
        "bool_not_int": True,
        "strings_must_be_str": True,
        "trimmed_fields": ["title", "display_name", "join_code"],
        "title_length": [1, 120],
        "display_name_length": [1, 40],
        "ttl_seconds": [10, 86400, 3600],
        "capacity": [1, 100, 20],
        "point_budget": [1, 100000, 100],
        "min_increment": [1, 1000, 1],
        "requested_role": ["participant", "observer"],
        "phase_action": ["start_bidding", "start_voting", "close"],
    },
    "auth": {
        "required_for": ["get_room_state", "change_phase", "close_room"],
        "header": "X-Session-Token",
        "missing_or_invalid_status": 401,
        "cross_room_status": 403,
        "change_phase_roles": ["owner", "moderator"],
        "close_room_roles": ["owner"],
    },
    "rate_limit": {"join_room": {"window_seconds": 60, "max_per_ip": 10, "status": 429, "error": "rate_limited"}},
    "phase": {
        "transitions": {
            "draft": {"start_bidding": "bidding", "close": "closed"},
            "bidding": {"start_voting": "voting", "close": "closed"},
            "voting": {"close": "closed"},
            "closed": {},
        },
        "illegal_status": 409,
        "expired_mutation_status": 409,
    },
    "errors": {"shape": {"status": "int", "error": "str", "message": "str"}, "codes": [400, 401, 403, 404, 409, 429]},
}

_join_rate = {}
_ROUTE_NAMES = set(ROUTES.keys())

def _now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

def _is_int(v):
    return type(v) is int

def _full_result(status_code=200, status='ok', error='', message='', room=None, participant=None, participants=None, items=None, bids=None, votes=None, finalization=None, session_token='', server_time=None):
    try:
        _sc = int(status_code)
    except Exception:
        _sc = 200
    if server_time is None:
        _st = _now_iso()
    elif isinstance(server_time, str):
        _st = server_time
    else:
        _st = ''
    return {
        'bids': bids if isinstance(bids, list) else [],
        'error': error if isinstance(error, str) else '',
        'finalization': finalization,
        'items': items if isinstance(items, list) else [],
        'message': message if isinstance(message, str) else '',
        'participant': participant if isinstance(participant, dict) else {},
        'participants': participants if isinstance(participants, list) else [],
        'room': room if isinstance(room, dict) else {},
        'server_time': _st,
        'session_token': session_token if isinstance(session_token, str) else '',
        'status': status,
        'status_code': _sc,
        'votes': votes if isinstance(votes, list) else [],
    }

def _err(status, error, message):
    return _full_result(status_code=status, status=status, error=str(error), message=str(message))

def _trim_str(v):
    if not isinstance(v, str):
        return None
    return v.strip()

def _call_db(transport, service, action, payload):
    fn = transport.get('call_db') if isinstance(transport, dict) else None
    if not callable(fn):
        return None
    try:
        return fn(service, action, payload)
    except TypeError:
        return None

def _headers(inputs):
    h = inputs.get('headers') if isinstance(inputs, dict) else None
    return h if isinstance(h, dict) else {}

def _extract_token(inputs):
    if not isinstance(inputs, dict):
        return None
    v = inputs.get('session_token')
    if isinstance(v, str) and v.strip():
        return v.strip()
    v = inputs.get('X-Session-Token')
    if isinstance(v, str) and v.strip():
        return v.strip()
    h = inputs.get('headers')
    if isinstance(h, dict):
        for k, val in h.items():
            if isinstance(k, str) and k.lower() == 'x-session-token' and isinstance(val, str) and val.strip():
                return val.strip()
    return None

def _unwrap(result, key):
    if isinstance(result, dict):
        if key in result and isinstance(result.get(key), dict):
            return result.get(key)
        return result
    return result

_ROOM_SUFFIX_MAP = (('id?', 'id'), ('title?', 'title'), ('capacity?', 'capacity'), ('min_increment?', 'min_increment'), ('point_budget?', 'point_budget'), ('ttl_seconds?', 'ttl_seconds'), ('join_code?', 'join_code'), ('phase?', 'phase'), ('created_at?', 'created_at'), ('expires_at?', 'expires_at'), ('voting_locked?', 'voting_locked'), ('finalized_at?', 'finalized_at'))

def _normalize_room_dict(d):
    if not isinstance(d, dict):
        return None
    out = {}
    _allowed = {plain for _suf, plain in _ROOM_SUFFIX_MAP}
    for _k, _v in d.items():
        if not isinstance(_k, str):
            continue
        _plain = _k[:-1] if _k.endswith('?') else _k
        if _plain in _allowed:
            if _plain in ('id', 'join_code') and isinstance(_v, str):
                _v = _v.strip()
            out[_plain] = _v
    return out
    return out

def _normalize_room_db(result):
    if not isinstance(result, dict):
        return None
    out = _normalize_room_dict(result) or {}
    _nested = None
    if isinstance(result.get('room?'), dict):
        _nested = result.get('room?')
    elif isinstance(result.get('room'), dict):
        _nested = result.get('room')
    if isinstance(_nested, dict) and _nested:
        out.update(_normalize_room_dict(_nested) or {})
    if not out:
        return None
    return out

def _room_db_error(result):
    if isinstance(result, dict):
        if result.get('error?') or result.get('error'):
            return str(result.get('error?') or result.get('message?') or result.get('error') or result.get('message') or 'failed to create room')
    return None

def _is_error_result(result):
    return isinstance(result, dict) and ('error' in result or 'code' in result and 'message' in result)

def auth_from_header(inputs, transport):
    token = _extract_token(inputs)
    if not token:
        return None, _err(401, 'unauthorized', 'missing session token')
    try:
        result = _call_db(transport, 'db/participants', 'get_by_session', {'session_token': token})
    except Exception:
        return None, _err(401, 'unauthorized', 'invalid session token')
    if not isinstance(result, dict):
        return None, _err(401, 'unauthorized', 'invalid session token')
    _err_val = result.get('error?') or result.get('error')
    _code_val = result.get('code?')
    if (isinstance(_err_val, str) and _err_val) or (_is_int(_code_val) and _code_val >= 400):
        return None, _err(401, 'unauthorized', 'invalid session token')
    participant = {}
    if isinstance(result.get('participant'), dict):
        participant = _normalize_participant_dict(result.get('participant')) or {}
    if (isinstance(_err_val, str) and _err_val) or (_is_int(_code_val) and _code_val >= 400):
        return None, _err(401, 'unauthorized', 'invalid session token')
    participant = {}
    _flat = _normalize_participant_dict(result) or {}
    for _k in ('id', 'room_id', 'role', 'session_token', 'display_name', 'created_at'):
        if not participant.get(_k) and _flat.get(_k):
            participant[_k] = _flat.get(_k)
    for _k in ('id', 'room_id'):
        if isinstance(participant.get(_k), str):
            participant[_k] = participant.get(_k).strip()
    if not participant or not participant.get('id') or not participant.get('room_id'):
        return None, _err(401, 'unauthorized', 'invalid session token')
    return participant, None

def _client_ip(inputs):
    h = _headers(inputs)
    for k in ('client_ip', 'remote_addr'):
        v = inputs.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    for k in ('X-Forwarded-For', 'x-forwarded-for'):
        v = h.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip().split(',')[0].strip()
    v = inputs.get('X-Forwarded-For')
    if isinstance(v, str) and v.strip():
        return v.strip().split(',')[0].strip()
    return 'unknown'

def _rate_limit_join(inputs):
    ip = _client_ip(inputs)
    now = time.time()
    lst = _join_rate.get(ip, [])
    lst = [t for t in lst if now - t < 60]
    if len(lst) >= 10:
        _join_rate[ip] = lst
        return _err(429, 'rate_limited', 'too many join attempts')
    lst.append(now)
    _join_rate[ip] = lst
    return None

def lazy_ttl(room, transport, now, actor=None, mutate=False):
    if not isinstance(room, dict) or not room.get('id'):
        return room, False, None
    old_phase = room.get('phase')
    result = None
    try:
        result = _call_db(transport, 'db/rooms', 'lazy_expire', {'room_id': room['id'], 'now': now})
    except Exception:
        result = None
    returned_room = None
    expired_flag = False
    if isinstance(result, dict):
        returned_room = _normalize_room_db(result)
        if result.get('expired?') is True:
            expired_flag = True
    effective = returned_room if returned_room else room
    if not expired_flag:
        exp = effective.get('expires_at') if isinstance(effective, dict) else None
        if isinstance(exp, str) and isinstance(now, str) and exp <= now and effective.get('phase') != 'closed':
            if returned_room is not None:
                expired_flag = True
    if effective.get('phase') == 'closed' and old_phase != 'closed' and isinstance(result, dict) and result.get('expired?') is True:
        expired_flag = True
    expired = bool(expired_flag)
    finalization = None
    if expired and old_phase != 'closed':
        if isinstance(effective, dict) and effective.get('phase') != 'closed':
            effective = dict(effective)
            effective['phase'] = 'closed'
        try:
            fres = _call_db(transport, 'db/finalizations', 'compute_and_store', {'room_id': room['id'], 'now': now, 'action': 'compute_and_store'})
            finalization = _normalize_finalization(fres)
        except Exception:
            finalization = None
        actor_id = actor.get('id') if isinstance(actor, dict) else None
        actor_name = actor.get('display_name') if isinstance(actor, dict) and actor.get('display_name') else 'system'
        events = [
            {'room_id': room['id'], 'event_type': 'room_expired', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room['id']}},
            {'room_id': room['id'], 'event_type': 'phase_changed', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room['id'], 'from_phase': old_phase, 'to_phase': 'closed', 'reason': 'expired'}},
        ]
        try:
            _clean_events = []
            for _ev in events:
                _e = dict(_ev)
                if _e.get('actor_participant_id') is None:
                    _e.pop('actor_participant_id', None)
                _clean_events.append(_e)
            _call_db(transport, 'db/audit_events', 'append_events_batch', {'events': _clean_events})
        except Exception:
            pass
    return effective, expired, finalization

def _normalize_finalization(result):
    if result is None:
        return None
    if isinstance(result, dict):
        if 'result' in result:
            return result.get('result')
        if 'finalization' in result:
            return result.get('finalization')
        if 'error' in result and not result.get('id') and not result.get('room_id'):
            return None
        return result
    return result

def _participant_out(p, fallback=None):
    _pn = _normalize_participant_dict(p) if isinstance(p, dict) else {}
    p = _pn if isinstance(_pn, dict) else {}
    _fb = _normalize_participant_dict(fallback) if isinstance(fallback, dict) else {}
    fb = _fb if isinstance(_fb, dict) else {}
    return {
        'id': p.get('id') or fb.get('id'),
        'room_id': p.get('room_id') or fb.get('room_id'),
        'display_name': p.get('display_name') or fb.get('display_name'),
        'role': p.get('role') or fb.get('role'),
        'session_token': p.get('session_token') or fb.get('session_token') or '',
        'created_at': p.get('created_at') or fb.get('created_at'),
    }

def _room_out(room):
    if not isinstance(room, dict):
        return {}
    phase = room.get('phase')
    vl = room.get('voting_locked')
    if isinstance(vl, bool):
        voting_locked = vl
    elif _is_int(vl):
        voting_locked = bool(vl)
    elif vl is None:
        voting_locked = False
    else:
        voting_locked = bool(vl)
    return {
        'id': room.get('id').strip() if isinstance(room.get('id'), str) else room.get('id'),
        'join_code': room.get('join_code').strip() if isinstance(room.get('join_code'), str) else room.get('join_code'),
        'title': room.get('title'),
        'capacity': room.get('capacity'),
        'ttl_seconds': room.get('ttl_seconds'),
        'expires_at': room.get('expires_at'),
        'point_budget': room.get('point_budget'),
        'min_increment': room.get('min_increment'),
        'phase': phase,
        'voting_locked': voting_locked,
        'bidding_locked': (phase != 'bidding'),
        'created_at': room.get('created_at'),
        'finalized_at': room.get('finalized_at'),
    }

def _get_room(transport, room_id):
    try:
        result = _call_db(transport, 'db/rooms', 'get_room', {'room_id': room_id})
    except Exception:
        return None
    if isinstance(result, dict):
        if _room_db_error(result):
            return None
        _norm = _normalize_room_db(result)
        if _norm and _norm.get('id'):
            return _norm
    return None

def _validate_opt_int(inputs, field, default, lo, hi):
    if field not in inputs or inputs.get(field) is None:
        return default, None
    v = inputs.get(field)
    if not _is_int(v):
        return None, _err(400, 'bad_request', f'{field} must be an integer')
    if v < lo or v > hi:
        return None, _err(400, 'bad_request', f'{field} out of range')
    return v, None

def _validate_req_str(inputs, field, min_len, max_len):
    if field not in inputs:
        return None, _err(400, 'bad_request', f'{field} is required')
    v = _trim_str(inputs.get(field))
    if v is None:
        return None, _err(400, 'bad_request', f'{field} must be a string')
    if len(v) < min_len or len(v) > max_len:
        return None, _err(400, 'bad_request', f'{field} length invalid')
    return v, None

def _audit_single(transport, room_id, event_type, actor, now, details):
    try:
        _payload = {'room_id': room_id, 'event_type': event_type, 'actor_display_name': actor.get('display_name') if isinstance(actor, dict) and isinstance(actor.get('display_name'), str) and actor.get('display_name') else 'system', 'created_at': now, 'details': details}
        if isinstance(actor, dict) and isinstance(actor.get('id'), str) and actor.get('id'):
            _payload['actor_participant_id'] = actor.get('id')
        _call_db(transport, 'db/audit_events', 'append_event', _payload)
    except Exception:
        pass

def _audit_batch(transport, events):
    try:
        _clean = []
        for _ev in (events if isinstance(events, list) else []):
            if isinstance(_ev, dict):
                _e = dict(_ev)
                if _e.get('actor_participant_id') is None:
                    _e.pop('actor_participant_id', None)
                _clean.append(_e)
            else:
                _clean.append(_ev)
        _call_db(transport, 'db/audit_events', 'append_events_batch', {'events': _clean})
    except Exception:
        pass

def _create_participant(transport, room_id, display_name, role, token, allow_fallback=True):
    payload = {'room_id': room_id, 'display_name': display_name, 'role': role, 'session_token': token}
    result = None
    try:
        result = _call_db(transport, 'db/participants', 'create_participant_checked', payload)
    except Exception as e:
        result = {'error': str(e)}
    if allow_fallback and isinstance(result, dict):
        _err_q = result.get('error?')
        msg = _err_q.lower() if isinstance(_err_q, str) else ''
        if msg and any(s in msg for s in ('unknown', 'not found', 'unavailable', 'no such', 'unsupported', 'invalid action')):
            try:
                result2 = _call_db(transport, 'db/participants', 'create_participant', payload)
                if result2 is not None:
                    result = result2
            except Exception:
                pass
    return result

_PARTICIPANT_KEYS = ('id', 'room_id', 'display_name', 'role', 'session_token', 'created_at')

def _normalize_participant_dict(d):
    if not isinstance(d, dict):
        return None
    out = {}
    for _k, _v in d.items():
        if not isinstance(_k, str):
            continue
        _plain = _k[:-1] if _k.endswith('?') else _k
        if _plain in _PARTICIPANT_KEYS:
            out[_plain] = _v
    return out

def _participant_error_info(result):
    if not isinstance(result, dict):
        return ('failed to create participant', None)
    err_val = result.get('error') or result.get('error?')
    code_val = None
    for _ck in ('code', 'code?', 'status'):
        _cv = result.get(_ck)
        if _is_int(_cv):
            code_val = _cv
            break
    if isinstance(err_val, str) and err_val:
        return (err_val, code_val if _is_int(code_val) else None)
    if _is_int(code_val) and code_val >= 400:
        return (err_val if isinstance(err_val, str) and err_val else 'failed to create participant', code_val)
    return None

def _extract_participant(result):
    if isinstance(result, dict):
        _nested = None
        if isinstance(result.get('participant'), dict):
            _nested = result.get('participant')
        elif isinstance(result.get('participant?'), dict):
            _nested = result.get('participant?')
        if isinstance(_nested, dict):
            return _normalize_participant_dict(_nested)
        _norm = _normalize_participant_dict(result)
        if _norm and _norm.get('id'):
            return _norm
    return None

def _handle_health(inputs, transport):
    return {'status_code': 200, 'status': 'ok'}

def _handle_create_room(inputs, transport):
    _in = dict(inputs) if isinstance(inputs, dict) else {}
    for _f in ('capacity', 'min_increment', 'point_budget', 'ttl_seconds'):
        _q = _f + '?'
        if _q in _in:
            if (_f not in _in or _in.get(_f) is None) and _in.get(_q) is not None:
                _in[_f] = _in.get(_q)
            _in.pop(_q, None)
    inputs = _in
    title, e = _validate_req_str(inputs, 'title', 1, 120)
    if e: return e
    display_name, e = _validate_req_str(inputs, 'display_name', 1, 40)
    if e: return e
    ttl, e = _validate_opt_int(inputs, 'ttl_seconds', 3600, 10, 86400)
    if e: return e
    capacity, e = _validate_opt_int(inputs, 'capacity', 20, 1, 100)
    if e: return e
    point_budget, e = _validate_opt_int(inputs, 'point_budget', 100, 1, 100000)
    if e: return e
    min_increment, e = _validate_opt_int(inputs, 'min_increment', 1, 1, 1000)
    if e: return e
    now = _now_iso()
    _room_payload = {'title': title, 'capacity?': capacity, 'min_increment?': min_increment, 'point_budget?': point_budget, 'ttl_seconds?': ttl}
    try:
        result = _call_db(transport, 'db/rooms', 'create_room', _room_payload)
    except Exception as ex:
        return _err(400, 'bad_request', str(ex))
    if not isinstance(result, dict):
        return _err(400, 'bad_request', 'failed to create room')
    _rerr = result.get('error?') if isinstance(result.get('error?'), str) and result.get('error?') else (result.get('error') if isinstance(result.get('error'), str) and result.get('error') else None)
    room = _normalize_room_db(result)
    if _rerr:
        return _err(400, 'bad_request', str(result.get('error?') or result.get('message?') or result.get('error') or result.get('message') or 'failed to create room'))
    if not room or not room.get('id'):
        _msg = result.get('message?') or result.get('message')
        if isinstance(_msg, str) and _msg:
            return _err(400, 'bad_request', str(_msg))
        return _err(400, 'bad_request', 'failed to create room')
    token = secrets.token_urlsafe(32)
    pres = _create_participant(transport, room.get('id'), display_name, 'owner', token, allow_fallback=True)
    _perr_info = _participant_error_info(pres)
    if _perr_info:
        return _err(400, 'bad_request', _perr_info[0])
    participant = _extract_participant(pres)
    if not participant or not participant.get('id'):
        return _err(400, 'bad_request', 'failed to create participant')
    if not isinstance(participant.get('session_token'), str) or not participant.get('session_token'):
        _raw_tok = None
        if isinstance(pres, dict):
            _raw_tok = pres.get('session_token') or pres.get('session_token?')
        if isinstance(_raw_tok, str) and _raw_tok:
            participant = dict(participant)
            participant['session_token'] = _raw_tok
    _ret_tok = participant.get('session_token') if isinstance(participant, dict) else None
    if isinstance(_ret_tok, str) and _ret_tok.strip():
        if _ret_tok.strip() != token.strip():
            return _err(400, 'bad_request', 'failed to create participant')
        participant = dict(participant)
        participant['session_token'] = token
    _audit_single(transport, room.get('id'), 'room_created', participant, now, {'room_id': room.get('id'), 'title': title})
    _pout = _participant_out(participant, {'room_id': room.get('id'), 'display_name': display_name, 'role': 'owner', 'session_token': token})
    _tok = _pout.get('session_token') if isinstance(_pout.get('session_token'), str) and _pout.get('session_token') else token
    _pout['session_token'] = _tok
    if _pout.get('room_id') != room.get('id') or _pout.get('role') != 'owner':
        return _err(400, 'bad_request', 'failed to create participant')
    return _full_result(status_code=201, status='ok', error='', message='Room created', room=_room_out(room), participant=_pout, session_token=_tok, participants=[_pout], bids=[], items=[], votes=[], finalization=None, server_time=_now_iso())

def _handle_join_room(inputs, transport):
    rl = _rate_limit_join(inputs)
    if rl: return rl
    join_code, e = _validate_req_str(inputs, 'join_code', 1, 1000000)
    if e: return e
    display_name, e = _validate_req_str(inputs, 'display_name', 1, 40)
    if e: return e
    requested_role = 'participant'
    if 'requested_role' in inputs and inputs.get('requested_role') is not None:
        rr = _trim_str(inputs.get('requested_role'))
        if rr is None or rr not in ('participant', 'observer'):
            return _err(400, 'bad_request', 'requested_role invalid')
        requested_role = rr
    now = _now_iso()
    try:
        rres = _call_db(transport, 'db/rooms', 'get_room_by_join_code', {'join_code': join_code})
    except Exception:
        rres = None
    room = None
    if isinstance(rres, dict):
        room = _normalize_room_db(rres)
    if not room or not room.get('id'):
        return _err(404, 'not_found', 'room not found')
    effective, expired, _fin = lazy_ttl(room, transport, now, actor=None, mutate=True)
    if expired or (isinstance(effective, dict) and effective.get('phase') == 'closed'):
        return _err(409, 'conflict', 'room expired/closed')
    room = effective
    token = secrets.token_urlsafe(32)
    pres = _create_participant(transport, room.get('id'), display_name, requested_role, token, allow_fallback=True)
    _perr_info = _participant_error_info(pres)
    if _perr_info:
        if not isinstance(pres, dict):
            return _err(409, 'conflict', 'failed to join room')
        msg, code = _perr_info
        if not _is_int(code) and _is_int(pres.get('status')):
            code = pres.get('status')
        low = msg.lower() if isinstance(msg, str) else ''
        if code == 409 or 'capacity' in low or 'full' in low or 'conflict' in low:
            return _err(409, 'conflict', msg)
        if _is_int(code) and code in (400, 401, 403, 404, 409, 429):
            errname = {400:'bad_request',401:'unauthorized',403:'forbidden',404:'not_found',409:'conflict',429:'rate_limited'}[code]
            return _err(code, errname, msg)
        return _err(409, 'conflict', msg)
    participant = _extract_participant(pres)
    if not participant or not participant.get('id'):
        return _err(409, 'conflict', 'failed to join room')
    if not isinstance(participant.get('session_token'), str) or not participant.get('session_token'):
        _raw_tok = None
        if isinstance(pres, dict):
            _raw_tok = pres.get('session_token') or pres.get('session_token?')
        if isinstance(_raw_tok, str) and _raw_tok:
            participant = dict(participant)
            participant['session_token'] = _raw_tok
    _ret_tok = participant.get('session_token') if isinstance(participant, dict) else None
    if isinstance(_ret_tok, str) and _ret_tok.strip():
        if _ret_tok.strip() != token.strip():
            return _err(409, 'conflict', 'failed to join room')
        participant = dict(participant)
        participant['session_token'] = token
    _audit_single(transport, room.get('id'), 'participant_joined', participant, now, {'room_id': room.get('id')})
    _pout = _participant_out(participant, {'room_id': room.get('id'), 'display_name': display_name, 'role': requested_role, 'session_token': token})
    _tok = _pout.get('session_token') if isinstance(_pout.get('session_token'), str) and _pout.get('session_token') else token
    _pout['session_token'] = _tok
    if _pout.get('room_id') != room.get('id'):
        return _err(409, 'conflict', 'failed to join room')
    try: _pres = _call_db(transport, 'db/participants', 'list_by_room', {'room_id': room.get('id')})
    except Exception: _pres = None
    _plist = _list_result(_pres, 'participants')
    if _plist:
        _plist = [_participant_out(_p) if isinstance(_p, dict) else _p for _p in _plist]
    if not _plist: _plist = [_pout]
    return _full_result(status_code=201, status='ok', error='', message='Joined room', room=_room_out(room), participant=_pout, session_token=_tok, participants=_plist, bids=[], items=[], votes=[], finalization=None, server_time=_now_iso())

def _list_result(result, key):
    if isinstance(result, list):
        return result
    if isinstance(result, dict):
        if isinstance(result.get(key), list):
            return result.get(key)
        if result.get('error'):
            return []
    return []

def _handle_get_room_state(inputs, transport):
    participant, e = auth_from_header(inputs, transport)
    if e: return e
    room_id_raw = inputs.get('room_id')
    room_id = _trim_str(room_id_raw) if room_id_raw is not None else None
    if room_id is None or room_id == '':
        return _err(400, 'bad_request', 'room_id is required')
    room = _get_room(transport, room_id)
    if not room:
        return _err(404, 'not_found', 'room not found')
    if ((_trim_str(participant.get('room_id')) if isinstance(participant.get('room_id'), str) else participant.get('room_id')) != room_id):
        return _err(401, 'unauthorized', 'invalid session token')
    now = _now_iso()
    effective, expired, fin_from_lazy = lazy_ttl(room, transport, now, actor=participant, mutate=False)
    room = effective
    try: pres = _call_db(transport, 'db/participants', 'list_by_room', {'room_id': room_id})
    except Exception: pres = None
    participants = _list_result(pres, 'participants')
    try: ires = _call_db(transport, 'db/items', 'list_by_room', {'room_id': room_id})
    except Exception: ires = None
    items_raw = _list_result(ires, 'items')
    try: bres = _call_db(transport, 'db/bids', 'list_by_room', {'room_id': room_id})
    except Exception: bres = None
    bids = _list_result(bres, 'bids')
    try: hres = _call_db(transport, 'db/bids', 'get_highest_per_item', {'room_id': room_id})
    except Exception: hres = None
    highest = {}
    if isinstance(hres, dict):
        if isinstance(hres.get('highest_per_item'), dict): highest = hres.get('highest_per_item')
        elif isinstance(hres.get('highest'), dict): highest = hres.get('highest')
        elif not hres.get('error'): highest = hres
    elif isinstance(hres, list):
        for b in hres:
            if isinstance(b, dict) and b.get('item_id'): highest[b.get('item_id')] = b
    try: vres = _call_db(transport, 'db/votes', 'list_by_room', {'room_id': room_id})
    except Exception: vres = None
    votes = _list_result(vres, 'votes')
    try: cres = _call_db(transport, 'db/votes', 'counts_by_room', {'room_id': room_id})
    except Exception: cres = None
    counts = {}
    if isinstance(cres, dict):
        if isinstance(cres.get('counts_by_room'), dict): counts = cres.get('counts_by_room')
        elif isinstance(cres.get('counts'), dict): counts = cres.get('counts')
        elif not cres.get('error'): counts = cres
    finalization = fin_from_lazy
    if finalization is None:
        try: fres = _call_db(transport, 'db/finalizations', 'get_by_room', {'room_id': room_id, 'action': 'get_by_room'})
        except Exception: fres = None
        finalization = _normalize_finalization(fres)
        if isinstance(finalization, dict) and finalization.get('error') and not finalization.get('room_id') and not finalization.get('id'):
            finalization = None
    if isinstance(room, dict) and room.get('phase') == 'closed' and finalization is None:
        try:
            fres2 = _call_db(transport, 'db/finalizations', 'compute_and_store', {'room_id': room_id, 'now': now, 'action': 'compute_and_store'})
            finalization = _normalize_finalization(fres2)
        except Exception:
            pass
    pmap = {}
    for p in participants:
        if isinstance(p, dict) and p.get('id'): pmap[p.get('id')] = p
    computed_highest = {}
    for b in bids:
        if not isinstance(b, dict): continue
        iid = b.get('item_id')
        if not iid: continue
        amt = b.get('amount') if _is_int(b.get('amount')) else (b.get('bid_amount') if _is_int(b.get('bid_amount')) else None)
        if amt is None: continue
        cur = computed_highest.get(iid)
        if cur is None or amt > cur[0]: computed_highest[iid] = (amt, b)
    items = []
    for it in items_raw:
        if not isinstance(it, dict):
            items.append(it); continue
        enriched = dict(it)
        iid = it.get('id')
        hb = highest.get(iid) if iid else None
        amt = None; bidder_id = None; bidder_name = None
        if isinstance(hb, dict):
            amt = hb.get('amount') if _is_int(hb.get('amount')) else (hb.get('bid_amount') if _is_int(hb.get('bid_amount')) else (hb.get('current_highest_bid') if _is_int(hb.get('current_highest_bid')) else None))
            bidder_id = hb.get('participant_id') or hb.get('bidder_participant_id') or hb.get('highest_bidder_participant_id') or hb.get('bidder_id')
            bidder_name = hb.get('bidder_display_name') or hb.get('highest_bidder_display_name') or hb.get('display_name')
        elif _is_int(hb):
            amt = hb
        if amt is None and iid in computed_highest:
            amt, bb = computed_highest[iid]
            bidder_id = bb.get('participant_id') or bb.get('bidder_participant_id')
        if bidder_id and not bidder_name:
            pp = pmap.get(bidder_id)
            if pp: bidder_name = pp.get('display_name')
        enriched['current_highest_bid'] = amt if _is_int(amt) else None
        enriched['highest_bidder_participant_id'] = bidder_id if bidder_id else None
        enriched['highest_bidder_display_name'] = bidder_name if bidder_name else None
        vc = counts.get(iid) if iid else 0
        if isinstance(vc, dict):
            vc = vc.get('count') if _is_int(vc.get('count')) else (vc.get('vote_count') if _is_int(vc.get('vote_count')) else 0)
        enriched['vote_count'] = vc if _is_int(vc) else 0
        items.append(enriched)
    _pout = _participant_out(participant) if isinstance(participant, dict) and participant else {}
    _tok = _extract_token(inputs) or (participant.get('session_token') if isinstance(participant, dict) else '') or ''
    return _full_result(status_code=200, status='ok', error='', message='', room=_room_out(room), participant=_pout, session_token=_tok if isinstance(_tok, str) else '', participants=participants, items=items, bids=bids, votes=votes, finalization=finalization if finalization is not None else None, server_time=now)

def _phase_action_value(inputs):
    for k in ('phase_action', 'body_action', 'requested_action'):
        if k in inputs and inputs.get(k) is not None:
            return inputs.get(k)
    a = inputs.get('action')
    if a not in _ROUTE_NAMES:
        return a
    body = inputs.get('body')
    if isinstance(body, dict):
        for k in ('phase_action', 'body_action', 'requested_action', 'action'):
            if body.get(k) is not None:
                return body.get(k)
    return a if a not in _ROUTE_NAMES else None

def _handle_change_phase(inputs, transport):
    participant, e = auth_from_header(inputs, transport)
    if e: return e
    room_id = _trim_str(inputs.get('room_id')) if inputs.get('room_id') is not None else None
    if not room_id:
        return _err(400, 'bad_request', 'room_id is required')
    room = _get_room(transport, room_id)
    if not room:
        return _err(404, 'not_found', 'room not found')
    if ((_trim_str(participant.get('room_id')) if isinstance(participant.get('room_id'), str) else participant.get('room_id')) != room_id):
        return _err(401, 'unauthorized', 'invalid session token')
    if participant.get('role') not in ('owner', 'moderator'):
        return _err(403, 'forbidden', 'forbidden')
    now = _now_iso()
    effective, expired, _fin = lazy_ttl(room, transport, now, actor=participant, mutate=True)
    if expired:
        return _err(409, 'conflict', 'room expired/closed')
    room = effective
    pa_raw = _phase_action_value(inputs)
    pa = _trim_str(pa_raw) if pa_raw is not None else None
    if pa is None or pa not in ('start_bidding', 'start_voting', 'close'):
        return _err(400, 'bad_request', 'invalid phase action')
    old_phase = room.get('phase')
    transitions = {'draft': {'start_bidding': 'bidding', 'close': 'closed'}, 'bidding': {'start_voting': 'voting', 'close': 'closed'}, 'voting': {'close': 'closed'}, 'closed': {}}
    mp = transitions.get(old_phase, {})
    if pa not in mp:
        return _err(409, 'conflict', 'illegal phase transition')
    new_phase = mp[pa]
    try: ures = _call_db(transport, 'db/rooms', 'update_phase', {'room_id': room_id, 'phase': new_phase})
    except Exception as ex: return _err(400, 'bad_request', str(ex))
    effective_room = room
    if isinstance(ures, dict):
        _norm = _normalize_room_db(ures)
        if _norm: effective_room = _norm
        elif _room_db_error(ures): return _err(409, 'conflict', _room_db_error(ures))
    if isinstance(effective_room, dict) and effective_room.get('phase') is None:
        effective_room = dict(effective_room); effective_room['phase'] = new_phase
    finalization = None
    actor_id = participant.get('id'); actor_name = participant.get('display_name')
    if pa == 'start_voting':
        try: _call_db(transport, 'db/rooms', 'set_voting_locked', {'room_id': room_id})
        except Exception: pass
        events = [
            {'room_id': room_id, 'event_type': 'bidding_locked', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': new_phase}},
            {'room_id': room_id, 'event_type': 'phase_changed', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': new_phase}},
        ]
        _audit_batch(transport, events)
    elif pa == 'start_bidding':
        _audit_single(transport, room_id, 'phase_changed', participant, now, {'room_id': room_id, 'from_phase': old_phase, 'to_phase': new_phase})
    elif pa == 'close':
        try:
            fres = _call_db(transport, 'db/finalizations', 'compute_and_store', {'room_id': room_id, 'now': now, 'action': 'compute_and_store'})
            finalization = _normalize_finalization(fres)
        except Exception: pass
        events = [
            {'room_id': room_id, 'event_type': 'phase_changed', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': new_phase}},
            {'room_id': room_id, 'event_type': 'room_closed', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': new_phase}},
        ]
        _audit_batch(transport, events)
        if isinstance(effective_room, dict) and not effective_room.get('finalized_at'):
            r2 = _get_room(transport, room_id)
            if r2: effective_room = r2
    _pout = _participant_out(participant)
    _tok = _extract_token(inputs) or (participant.get('session_token') if isinstance(participant, dict) else '') or ''
    try: _pres = _call_db(transport, 'db/participants', 'list_by_room', {'room_id': room_id})
    except Exception: _pres = None
    try: _ires = _call_db(transport, 'db/items', 'list_by_room', {'room_id': room_id})
    except Exception: _ires = None
    try: _bres = _call_db(transport, 'db/bids', 'list_by_room', {'room_id': room_id})
    except Exception: _bres = None
    try: _vres = _call_db(transport, 'db/votes', 'list_by_room', {'room_id': room_id})
    except Exception: _vres = None
    return _full_result(status_code=200, status='ok', error='', message='', room=_room_out(effective_room), participant=_pout, session_token=_tok if isinstance(_tok, str) else '', participants=_list_result(_pres, 'participants'), items=_list_result(_ires, 'items'), bids=_list_result(_bres, 'bids'), votes=_list_result(_vres, 'votes'), finalization=finalization, server_time=_now_iso())

def _handle_close_room(inputs, transport):
    participant, e = auth_from_header(inputs, transport)
    if e: return e
    room_id = _trim_str(inputs.get('room_id')) if inputs.get('room_id') is not None else None
    if not room_id:
        return _err(400, 'bad_request', 'room_id is required')
    room = _get_room(transport, room_id)
    if not room:
        return _err(404, 'not_found', 'room not found')
    if ((_trim_str(participant.get('room_id')) if isinstance(participant.get('room_id'), str) else participant.get('room_id')) != room_id):
        return _err(401, 'unauthorized', 'invalid session token')
    if participant.get('role') != 'owner':
        return _err(403, 'forbidden', 'forbidden')
    now = _now_iso()
    old_phase = room.get('phase')
    effective, expired, fin_lazy = lazy_ttl(room, transport, now, actor=participant, mutate=True)
    if expired:
        _pout = _participant_out(participant)
        _tok = _extract_token(inputs) or (participant.get('session_token') if isinstance(participant, dict) else '') or ''
        try: _pres = _call_db(transport, 'db/participants', 'list_by_room', {'room_id': room_id})
        except Exception: _pres = None
        try: _ires = _call_db(transport, 'db/items', 'list_by_room', {'room_id': room_id})
        except Exception: _ires = None
        try: _bres = _call_db(transport, 'db/bids', 'list_by_room', {'room_id': room_id})
        except Exception: _bres = None
        try: _vres = _call_db(transport, 'db/votes', 'list_by_room', {'room_id': room_id})
        except Exception: _vres = None
        return _full_result(status_code=200, status='ok', error='', message='', room=_room_out(effective), participant=_pout, session_token=_tok if isinstance(_tok, str) else '', participants=_list_result(_pres, 'participants'), items=_list_result(_ires, 'items'), bids=_list_result(_bres, 'bids'), votes=_list_result(_vres, 'votes'), finalization=fin_lazy, server_time=_now_iso())
    if isinstance(effective, dict) and effective.get('phase') == 'closed':
        finalization = None
        try:
            fres = _call_db(transport, 'db/finalizations', 'get_by_room', {'room_id': room_id, 'action': 'get_by_room'})
            finalization = _normalize_finalization(fres)
        except Exception: pass
        if finalization is None:
            try:
                fres2 = _call_db(transport, 'db/finalizations', 'compute_and_store', {'room_id': room_id, 'now': now, 'action': 'compute_and_store'})
                finalization = _normalize_finalization(fres2)
            except Exception: pass
        _pout = _participant_out(participant)
        _tok = _extract_token(inputs) or (participant.get('session_token') if isinstance(participant, dict) else '') or ''
        try: _pres = _call_db(transport, 'db/participants', 'list_by_room', {'room_id': room_id})
        except Exception: _pres = None
        try: _ires = _call_db(transport, 'db/items', 'list_by_room', {'room_id': room_id})
        except Exception: _ires = None
        try: _bres = _call_db(transport, 'db/bids', 'list_by_room', {'room_id': room_id})
        except Exception: _bres = None
        try: _vres = _call_db(transport, 'db/votes', 'list_by_room', {'room_id': room_id})
        except Exception: _vres = None
        return _full_result(status_code=200, status='ok', error='', message='', room=_room_out(effective), participant=_pout, session_token=_tok if isinstance(_tok, str) else '', participants=_list_result(_pres, 'participants'), items=_list_result(_ires, 'items'), bids=_list_result(_bres, 'bids'), votes=_list_result(_vres, 'votes'), finalization=finalization, server_time=_now_iso())
    room = effective; old_phase = room.get('phase')
    try: ures = _call_db(transport, 'db/rooms', 'update_phase', {'room_id': room_id, 'phase': 'closed'})
    except Exception as ex: return _err(400, 'bad_request', str(ex))
    effective_room = room
    if isinstance(ures, dict):
        _norm = _normalize_room_db(ures)
        if _norm: effective_room = _norm
    finalization = None
    try:
        fres = _call_db(transport, 'db/finalizations', 'compute_and_store', {'room_id': room_id, 'now': now, 'action': 'compute_and_store'})
        finalization = _normalize_finalization(fres)
    except Exception: pass
    actor_id = participant.get('id'); actor_name = participant.get('display_name')
    events = [
        {'room_id': room_id, 'event_type': 'room_closed', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': 'closed'}},
        {'room_id': room_id, 'event_type': 'phase_changed', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': 'closed'}},
        {'room_id': room_id, 'event_type': 'finalized', 'actor_participant_id': actor_id, 'actor_display_name': actor_name, 'created_at': now, 'details': {'room_id': room_id, 'from_phase': old_phase, 'to_phase': 'closed'}},
    ]
    _audit_batch(transport, events)
    if isinstance(effective_room, dict) and not effective_room.get('finalized_at'):
        r2 = _get_room(transport, room_id)
        if r2 and r2.get('finalized_at'): effective_room = r2
        elif r2 and isinstance(effective_room, dict) and effective_room.get('phase') is None: effective_room = r2
    _pout = _participant_out(participant)
    _tok = _extract_token(inputs) or (participant.get('session_token') if isinstance(participant, dict) else '') or ''
    try: _pres = _call_db(transport, 'db/participants', 'list_by_room', {'room_id': room_id})
    except Exception: _pres = None
    try: _ires = _call_db(transport, 'db/items', 'list_by_room', {'room_id': room_id})
    except Exception: _ires = None
    try: _bres = _call_db(transport, 'db/bids', 'list_by_room', {'room_id': room_id})
    except Exception: _bres = None
    try: _vres = _call_db(transport, 'db/votes', 'list_by_room', {'room_id': room_id})
    except Exception: _vres = None
    return _full_result(status_code=200, status='ok', error='', message='', room=_room_out(effective_room), participant=_pout, session_token=_tok if isinstance(_tok, str) else '', participants=_list_result(_pres, 'participants'), items=_list_result(_ires, 'items'), bids=_list_result(_bres, 'bids'), votes=_list_result(_vres, 'votes'), finalization=finalization, server_time=_now_iso())

def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}
    action = inputs.get('action')
    route_id = inputs.get('route_id')
    dispatch = None
    if isinstance(action, str) and action in _ROUTE_NAMES:
        dispatch = action
    elif isinstance(route_id, str) and route_id in _ROUTE_NAMES:
        dispatch = route_id
    elif isinstance(action, str) and action:
        dispatch = action
    elif isinstance(route_id, str) and route_id:
        dispatch = route_id
    try:
        if dispatch == 'health':
            return _handle_health(inputs, transport)
        elif dispatch == 'create_room':
            return _handle_create_room(inputs, transport)
        elif dispatch == 'join_room':
            return _handle_join_room(inputs, transport)
        elif dispatch == 'get_room_state':
            return _handle_get_room_state(inputs, transport)
        elif dispatch == 'change_phase':
            return _handle_change_phase(inputs, transport)
        elif dispatch == 'close_room':
            return _handle_close_room(inputs, transport)
        else:
            return _err(400, 'bad_request', 'unknown action')
    except Exception as ex:
        return _err(400, 'bad_request', str(ex))
