from datetime import datetime, timezone

ROUTES = [
    {
        'route_id': 'reset_ops.reset_all',
        'action': 'reset_all',
        'auth': 'passcode',
        'inputs': {'confirmation': 'string'},
        'outputs': {'status_code': 'int', 'reset': 'boolean?', 'profile': 'dict?', 'settings': 'dict?', 'error': 'string?'},
    }
]

OUTBOUND_BRIDGES = [
    {'target': 'db/run_events', 'actions': ['clear_all']},
    {'target': 'db/artifacts', 'actions': ['clear_all']},
    {'target': 'db/notes', 'actions': ['clear_all']},
    {'target': 'db/tasks', 'actions': ['clear_all']},
    {'target': 'db/agent_profiles', 'actions': ['clear_all', 'ensure_default']},
    {'target': 'db/settings', 'actions': ['clear_all', 'ensure_defaults']},
]

ALLOWED_CALLERS = ['frontend']

RULES = {
    'reset_all': {
        'auth': 'passcode',
        'inputs': {'confirmation': 'string'},
        'outputs': {'status_code': 'int', 'reset': 'boolean?', 'profile': 'dict?', 'settings': 'dict?', 'error': 'string?'},
    }
}


def handle(inputs, transport):
    inputs = inputs or {}
    transport = transport or {}
    action = transport.get('action') or inputs.get('action')
    if action and action != 'reset_all':
        return {'status_code': 400, 'error': 'unknown action'}
    if inputs.get('confirmation') != 'RESET':
        return {'status_code': 400, 'error': "confirmation must be exactly 'RESET'"}
    call_db = transport['call_db']
    call_db('db/run_events', 'clear_all', {})
    call_db('db/artifacts', 'clear_all', {})
    call_db('db/notes', 'clear_all', {})
    call_db('db/tasks', 'clear_all', {})
    call_db('db/agent_profiles', 'clear_all', {})
    call_db('db/settings', 'clear_all', {})
    call_db('db/agent_profiles', 'ensure_default', {'created_at': datetime.now(timezone.utc).isoformat()})
    call_db('db/settings', 'ensure_defaults', {})
    return {'status_code': 200, 'reset': True, 'profile': {'name': 'Agent', 'description': ''}, 'settings': {'theme': 'system', 'density': 'comfortable'}}
