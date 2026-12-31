"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/projects_list_create'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/projects', 'db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'projects_list_create_list', 'method': 'GET', 'path': '/api/projects', 'action': 'list_projects', 'auth': 'authenticated'}, {'route_id': 'projects_list_create_create', 'method': 'POST', 'path': '/api/projects', 'action': 'create_project', 'auth': 'authenticated'}]
RULES = []
