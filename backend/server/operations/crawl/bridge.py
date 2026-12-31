"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/crawl'
OUTBOUND_BRIDGES = []
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'crawl.start', 'method': 'POST', 'path': '/api/crawl/start', 'action': 'start_crawl', 'auth': 'none'}]
RULES = []
