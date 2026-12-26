"""Bridge for db/rooms.

Guards every incoming call for server/db/rooms/logic.py.
Note: bidding_locked is derived in API layer as phase!='bidding', not stored in rooms table.
"""

SERVICE_KEY = 'db/rooms'
ALLOWED_CALLERS = ['operations/room_lifecycle', 'operations/items_bidding_voting', 'operations/moderation_finalization']
OUTBOUND_BRIDGES = {}
ROUTES = {}
FEEDS = {'db/rooms': {'allowed_callers': ALLOWED_CALLERS, 'outbound_bridges': [], 'routes': []}}
ACTION_CONTRACTS = {'create_room': {'inputs': {'title': 'string', 'capacity?': 'int', 'ttl_seconds?': 'int', 'point_budget?': 'int', 'min_increment?': 'int'}, 'outputs': {'capacity?': 'int', 'created_at?': 'string', 'error?': 'string', 'expired?': 'boolean', 'expires_at?': 'string', 'finalized_at?': 'string', 'id?': 'string', 'join_code?': 'string', 'message?': 'string', 'min_increment?': 'int', 'phase?': 'string', 'point_budget?': 'int', 'room?': 'dict', 'title?': 'string', 'ttl_seconds?': 'int', 'voting_locked?': 'int'}}, 'get_room_by_join_code': {'inputs': {'join_code': 'string'}, 'outputs': 'dict?'}}

KNOWN_ACTIONS = ('create_room', 'get_room', 'get_room_by_join_code', 'list_expired', 'update_phase', 'set_voting_locked', 'lazy_expire')

RULES = [
    {'action': 'create_room', 'fn': 'validate_create_room'},
    {'action': 'get_room', 'fn': 'validate_get_room'},
    {'action': 'get_room_by_join_code', 'fn': 'validate_get_room_by_join_code'},
    {'action': 'list_expired', 'fn': 'validate_list_expired'},
    {'action': 'update_phase', 'fn': 'validate_update_phase'},
    {'action': 'set_voting_locked', 'fn': 'validate_set_voting_locked'},
    {'action': 'lazy_expire', 'fn': 'validate_lazy_expire'},
]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_iso8601(value):
    text = value.strip()
    if not text:
        return False
    try:
        from datetime import datetime
        candidate = text[:-1] + '+00:00' if text.endswith('Z') else text
        datetime.fromisoformat(candidate)
        return True
    except Exception:
        return False


def validate_known_action(inputs, transport):
    action = inputs.get('action') if isinstance(inputs, dict) else None
    if action not in KNOWN_ACTIONS:
        return (False, 'unknown_action')
    return (True, '')


def validate_create_room(inputs, transport):
    for field in ('ttl_seconds', 'capacity', 'point_budget', 'min_increment'):
        suffixed = field + '?'
        if suffixed in inputs:
            if field not in inputs:
                inputs[field] = inputs.pop(suffixed)
            else:
                inputs.pop(suffixed)
    title = inputs.get('title')
    if not isinstance(title, str) or not title.strip():
        return (False, 'title is required and must be a non-empty string')
    title = title.strip()
    if len(title) < 1 or len(title) > 120:
        return (False, 'title length must be 1-120 after trim')
    inputs['title'] = title
    specs = (
        ('ttl_seconds', 10, 86400, 3600),
        ('capacity', 1, 100, 20),
        ('point_budget', 1, 100000, 100),
        ('min_increment', 1, 1000, 1),
    )
    for field, lo, hi, default in specs:
        if field not in inputs or inputs.get(field) is None:
            inputs[field] = default
            continue
        value = inputs[field]
        if not _is_int(value):
            return (False, field + ' must be an integer')
        if value < lo or value > hi:
            return (False, field + ' must be between ' + str(lo) + ' and ' + str(hi))
    return (True, '')


def validate_get_room(inputs, transport):
    room_id = inputs.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return (False, 'room_id is required and must be a non-empty string')
    inputs['room_id'] = room_id.strip()
    return (True, '')


def validate_get_room_by_join_code(inputs, transport):
    join_code = inputs.get('join_code')
    if not isinstance(join_code, str) or not join_code.strip():
        return (False, 'join_code is required and must be a non-empty string')
    inputs['join_code'] = join_code.strip()
    return (True, '')


def validate_list_expired(inputs, transport):
    now = inputs.get('now')
    if not isinstance(now, str) or not now.strip():
        return (False, 'now is required and must be a non-empty string')
    if not _check_iso8601(now):
        return (False, 'now must be ISO8601')
    inputs['now'] = now.strip()
    return (True, '')


def validate_update_phase(inputs, transport):
    room_id = inputs.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return (False, 'room_id is required and must be a non-empty string')
    inputs['room_id'] = room_id.strip()
    phase = inputs.get('phase')
    if not isinstance(phase, str) or phase not in ('draft', 'bidding', 'voting', 'closed'):
        return (False, "phase is required and must be one of ('draft','bidding','voting','closed')")
    return (True, '')


def validate_set_voting_locked(inputs, transport):
    room_id = inputs.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return (False, 'room_id is required and must be a non-empty string')
    inputs['room_id'] = room_id.strip()
    return (True, '')


def validate_lazy_expire(inputs, transport):
    room_id = inputs.get('room_id')
    if not isinstance(room_id, str) or not room_id.strip():
        return (False, 'room_id is required and must be a non-empty string')
    inputs['room_id'] = room_id.strip()
    now = inputs.get('now')
    if not isinstance(now, str) or not now.strip():
        return (False, 'now is required and must be a non-empty string')
    if not _check_iso8601(now):
        return (False, 'now must be ISO8601')
    inputs['now'] = now.strip()
    return (True, '')


def _caller_from_transport(transport):
    if not isinstance(transport, dict):
        return None
    for key in ('caller', 'caller_id', 'service', 'source', 'from', 'caller_service'):
        value = transport.get(key)
        if value is not None:
            return value
    return None


def handle(inputs, transport=None):
    if not isinstance(inputs, dict):
        return {'error?': 'validation_error', 'message?': 'inputs must be an object'}
    caller = _caller_from_transport(transport)
    if caller is not None and caller not in ALLOWED_CALLERS:
        return {'error?': 'forbidden', 'message?': 'caller not allowed'}
    action = inputs.get('action')
    if action not in KNOWN_ACTIONS:
        return {'error?': 'unknown_action', 'message?': 'unknown action'}
    for rule in RULES:
        if rule.get('action') != action:
            continue
        fn_name = rule.get('fn')
        if not fn_name:
            continue
        fn = globals().get(fn_name)
        if fn is None:
            continue
        ok, message = fn(inputs, transport)
        if not ok:
            return {'error?': 'validation_error', 'message?': message}
    try:
        from . import logic
    except Exception:
        import logic
    return logic.handle(inputs, transport)


def forward(inputs, transport=None):
    return handle(inputs, transport)
