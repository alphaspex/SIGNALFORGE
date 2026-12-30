"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues_activity'
OUTBOUND_BRIDGES = ['db/issue_activity']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issues_activity_get', 'method': 'GET', 'path': '/issues/{id}/activity', 'action': 'list_activity', 'auth': 'session'}]
RULES = []
