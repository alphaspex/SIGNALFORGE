"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/project_update_delete'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/projects', 'db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'project_update_delete_update', 'method': 'PATCH', 'path': '/api/projects/{id}', 'action': 'update_project', 'auth': 'authenticated'}, {'route_id': 'project_update_delete_delete', 'method': 'DELETE', 'path': '/api/projects/{id}', 'action': 'delete_project', 'auth': 'authenticated'}]
RULES = []
