FEEDS = 'operations/reset_ops'

ROUTES = [
    {
        'route_id': 'reset_ops.reset_all',
        'method': 'POST',
        'path': '/api/reset',
        'action': 'reset_all',
        'feeds': 'operations/reset_ops',
        'inputs': {'confirmation': 'string'},
        'auth': 'passcode',
    },
]

OUTBOUND_BRIDGES = ['db/agent_profiles', 'db/artifacts', 'db/notes', 'db/run_events', 'db/settings', 'db/tasks']

ALLOWED_CALLERS = ['frontend']

RULES = [
    {
        'action': 'reset_all',
        'route_id': 'reset_ops.reset_all',
        'auth': 'passcode',
        'inputs': {'confirmation': 'string'},
        'outputs': {
            'status_code': 'int',
            'reset': 'boolean?',
            'profile': 'dict?',
            'settings': 'dict?',
            'error': 'string?',
        },
    },
]
