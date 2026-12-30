"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'operations/auth']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issues_list', 'method': 'GET', 'path': '/api/issues', 'action': 'issues_list', 'auth': 'required'}, {'route_id': 'issues_create', 'method': 'POST', 'path': '/api/issues', 'action': 'issues_create', 'auth': 'required'}, {'route_id': 'issues_update', 'method': 'PATCH', 'path': '/api/issues/{id}', 'action': 'issues_update', 'auth': 'required'}, {'route_id': 'issues_delete', 'method': 'DELETE', 'path': '/api/issues/{id}', 'action': 'issues_delete', 'auth': 'required'}]
RULES = []
