"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth'
OUTBOUND_BRIDGES = ['db/profiles', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_register', 'method': 'POST', 'path': '/api/auth/register', 'action': 'register', 'auth': 'public'}, {'route_id': 'auth_login', 'method': 'POST', 'path': '/api/auth/login', 'action': 'login', 'auth': 'public'}]
RULES = []
