"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/dashboard_stats'
OUTBOUND_BRIDGES = ['db/issue_activity', 'db/issues', 'db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'dashboard_stats_get', 'method': 'GET', 'path': '/dashboard/stats', 'action': 'dashboard_stats', 'auth': 'session'}]
RULES = []
