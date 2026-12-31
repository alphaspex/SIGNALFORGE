"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues_list_create'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issues_list_create_list', 'method': 'GET', 'path': '/api/issues', 'action': 'list', 'auth': 'authenticated'}, {'route_id': 'issues_list_create_create', 'method': 'POST', 'path': '/api/issues', 'action': 'create', 'auth': 'authenticated'}]
RULES = []
