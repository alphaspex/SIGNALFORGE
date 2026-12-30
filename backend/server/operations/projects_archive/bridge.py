"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/projects_archive'
OUTBOUND_BRIDGES = ['db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'projects_archive', 'method': 'DELETE', 'path': '/projects/{id}', 'action': 'projects_archive', 'auth': 'session'}]
RULES = []
