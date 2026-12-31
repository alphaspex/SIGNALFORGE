"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/snippets_get_update'
OUTBOUND_BRIDGES = ['db/snippets']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'snippets_get', 'method': 'GET', 'path': '/api/snippets/{id}', 'action': 'get_snippet', 'auth': 'required'}, {'route_id': 'snippets_update', 'method': 'PATCH', 'path': '/api/snippets/{id}', 'action': 'update_snippet', 'auth': 'required'}]
RULES = []
