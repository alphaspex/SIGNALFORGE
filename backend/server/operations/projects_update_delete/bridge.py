"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/projects_update_delete'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'projects_update', 'method': 'PATCH', 'path': '/api/projects/{id}', 'action': 'update_project', 'auth': 'required'}, {'route_id': 'projects_delete', 'method': 'DELETE', 'path': '/api/projects/{id}', 'action': 'delete_project', 'auth': 'required'}]
RULES = []
