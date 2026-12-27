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

OUTBOUND_BRIDGES = [
    {"target": "db/agent_profiles", "actions": ["clear_all", "ensure_default"]},
    {"target": "db/artifacts", "actions": ["clear_all"]},
    {"target": "db/notes", "actions": ["clear_all"]},
    {"target": "db/run_events", "actions": ["clear_all"]},
    {"target": "db/settings", "actions": ["clear_all", "ensure_defaults"]},
    {"target": "db/tasks", "actions": ["clear_all"]},
]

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
