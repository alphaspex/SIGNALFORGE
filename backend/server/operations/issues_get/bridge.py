"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues_get'
OUTBOUND_BRIDGES = ['db/issue_comments', 'db/issues']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issues_get', 'method': 'GET', 'path': '/issues/{id}', 'action': 'issues_get', 'auth': 'session'}]
RULES = []
