"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/health'
OUTBOUND_BRIDGES = ['db/projects']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'health_check', 'method': 'GET', 'path': '/health', 'action': 'health_check', 'auth': 'none'}]
RULES = []
