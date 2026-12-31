"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_current_user'
OUTBOUND_BRIDGES = ['db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_current_user_me', 'method': 'GET', 'path': '/api/auth/me', 'action': 'get_current_user', 'auth': 'session_cookie'}]
RULES = []
