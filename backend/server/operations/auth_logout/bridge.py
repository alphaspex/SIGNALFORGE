"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/auth_logout'
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'auth_logout', 'method': 'POST', 'path': '/api/auth/logout', 'action': 'logout', 'auth': 'required'}]
RULES = []
