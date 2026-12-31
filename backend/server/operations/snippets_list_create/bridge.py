"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/snippets_list_create'
OUTBOUND_BRIDGES = ['db/snippets']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'snippets_list', 'method': 'GET', 'path': '/api/snippets', 'action': 'list_snippets', 'auth': 'required'}, {'route_id': 'snippets_create', 'method': 'POST', 'path': '/api/snippets', 'action': 'create_snippet', 'auth': 'required'}]
RULES = []
