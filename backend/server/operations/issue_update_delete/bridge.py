"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issue_update_delete'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'db/sessions', 'db/users']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issue_update_delete_update', 'method': 'PATCH', 'path': '/api/issues/{id}', 'action': 'update_issue', 'auth': 'authenticated'}, {'route_id': 'issue_update_delete_delete', 'method': 'DELETE', 'path': '/api/issues/{id}', 'action': 'delete_issue', 'auth': 'authenticated'}]
RULES = []
