"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_login'
OUTBOUND_BRIDGES = ['db/issue_activity', 'db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_login', 'method': 'POST', 'path': '/auth/login', 'action': 'auth_login', 'auth': 'public'}]
RULES = []
