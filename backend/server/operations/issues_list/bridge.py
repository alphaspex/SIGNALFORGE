"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues_list'
OUTBOUND_BRIDGES = ['db/issues']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'issues_list', 'method': 'GET', 'path': '/issues', 'action': 'issues_list', 'auth': 'session'}]
RULES = []
