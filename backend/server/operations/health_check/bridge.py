"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/health_check'
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'health_check_health', 'method': 'GET', 'path': '/health', 'action': 'health', 'auth': 'none'}]
RULES = []
