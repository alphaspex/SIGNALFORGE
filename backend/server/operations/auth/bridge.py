"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth'
OUTBOUND_BRIDGES = ['db/users']
ALLOWED_CALLERS = ['operations/activity', 'operations/comments', 'operations/dashboard', 'operations/health', 'operations/issues', 'operations/projects']
ROUTES = [{'route_id': 'auth_signup', 'method': 'POST', 'path': '/api/auth/signup', 'action': 'signup', 'auth': 'none'}, {'route_id': 'auth_login', 'method': 'POST', 'path': '/api/auth/login', 'action': 'login', 'auth': 'none'}, {'route_id': 'auth_logout', 'method': 'POST', 'path': '/api/auth/logout', 'action': 'logout', 'auth': 'optional'}, {'route_id': 'auth_me', 'method': 'GET', 'path': '/api/auth/me', 'action': 'me', 'auth': 'required'}]
RULES = []
