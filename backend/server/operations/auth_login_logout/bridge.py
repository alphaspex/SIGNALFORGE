"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_login_logout'
OUTBOUND_BRIDGES = ['db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_login_logout_login', 'method': 'POST', 'path': '/api/auth/login', 'action': 'login', 'auth': 'public'}, {'route_id': 'auth_login_logout_logout', 'method': 'POST', 'path': '/api/auth/logout', 'action': 'logout', 'auth': 'authenticated'}]
RULES = []
