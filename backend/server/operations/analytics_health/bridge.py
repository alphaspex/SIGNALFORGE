"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/analytics_health'
OUTBOUND_BRIDGES = ['db/collections', 'db/snippets']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'analytics_summary', 'method': 'GET', 'path': '/api/analytics/summary', 'action': 'get_analytics_summary', 'auth': 'required'}, {'route_id': 'health_check', 'method': 'GET', 'path': '/api/health', 'action': 'health_check', 'auth': 'public'}]
RULES = []
