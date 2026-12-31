"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_me'
OUTBOUND_BRIDGES = ['db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_me', 'method': 'GET', 'path': '/api/auth/me', 'action': 'get_me', 'auth': 'required'}]
RULES = []
