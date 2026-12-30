"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/projects_get'
OUTBOUND_BRIDGES = ['db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'projects_get', 'method': 'GET', 'path': '/projects/{id}', 'action': 'projects_get', 'auth': 'session'}]
RULES = []
