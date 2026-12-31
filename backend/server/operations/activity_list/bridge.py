"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/activity_list'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'db/projects', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'activity_list', 'method': 'GET', 'path': '/api/activity', 'action': 'list_activity', 'auth': 'required'}]
RULES = []
