"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/dashboard'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'db/projects', 'operations/auth']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'dashboard_stats', 'method': 'GET', 'path': '/api/dashboard/stats', 'action': 'get_dashboard_stats', 'auth': 'required'}]
RULES = []
