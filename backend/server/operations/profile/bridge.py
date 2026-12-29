"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/profile'
OUTBOUND_BRIDGES = ['db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'profile_get', 'method': 'GET', 'path': '/api/profile', 'action': 'get_profile', 'auth': 'required'}, {'route_id': 'profile_update', 'method': 'POST', 'path': '/api/profile', 'action': 'update_profile', 'auth': 'required'}]
RULES = []
