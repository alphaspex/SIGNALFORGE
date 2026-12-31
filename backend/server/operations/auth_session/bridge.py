"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_session'
OUTBOUND_BRIDGES = ['db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_logout', 'method': 'POST', 'path': '/api/auth/logout', 'action': 'logout', 'auth': 'none'}, {'route_id': 'auth_me', 'method': 'GET', 'path': '/api/auth/me', 'action': 'me', 'auth': 'required'}]
RULES = []
