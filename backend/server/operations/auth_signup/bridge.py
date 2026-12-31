"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_signup'
OUTBOUND_BRIDGES = ['db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_signup_signup', 'method': 'POST', 'path': '/api/auth/signup', 'action': 'signup', 'auth': 'public'}]
RULES = []
