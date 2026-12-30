"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues_delete'
OUTBOUND_BRIDGES = ['db/issue_activity', 'db/issues']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issues_delete', 'method': 'DELETE', 'path': '/issues/{id}', 'action': 'issues_delete', 'auth': 'session'}]
RULES = []
