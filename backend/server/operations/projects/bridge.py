"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/projects'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/projects', 'operations/auth']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'projects_list', 'method': 'GET', 'path': '/api/projects', 'action': 'projects_list', 'auth': 'required'}, {'route_id': 'projects_create', 'method': 'POST', 'path': '/api/projects', 'action': 'projects_create', 'auth': 'required'}, {'route_id': 'projects_update', 'method': 'PATCH', 'path': '/api/projects/{id}', 'action': 'projects_update', 'auth': 'required'}, {'route_id': 'projects_delete', 'method': 'DELETE', 'path': '/api/projects/{id}', 'action': 'projects_delete', 'auth': 'required'}]
RULES = []
