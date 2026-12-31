"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/analytics_summary'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issues', 'db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'analytics_summary_summary', 'method': 'GET', 'path': '/api/analytics/summary', 'action': 'get_summary', 'auth': 'authenticated'}]
RULES = []
