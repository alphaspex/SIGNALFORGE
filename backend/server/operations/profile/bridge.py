"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/profile'
OUTBOUND_BRIDGES = ['db/profiles']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'profile_get', 'method': 'GET', 'path': '/api/profile', 'action': 'profile_get', 'auth': 'required'}, {'route_id': 'profile_save', 'method': 'POST', 'path': '/api/profile', 'action': 'profile_save', 'auth': 'required'}]
RULES = []
