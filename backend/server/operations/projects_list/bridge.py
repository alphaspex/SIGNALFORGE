"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/projects_list'
OUTBOUND_BRIDGES = ['db/projects', 'db/sessions']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'projects_list', 'method': 'GET', 'path': '/projects', 'action': 'projects_list', 'auth': 'session'}]
RULES = []
