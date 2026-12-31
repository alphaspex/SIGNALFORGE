"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/dashboard_summary'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'dashboard_summary', 'method': 'GET', 'path': '/api/dashboard/summary', 'action': 'get_dashboard_summary', 'auth': 'required'}]
RULES = []
