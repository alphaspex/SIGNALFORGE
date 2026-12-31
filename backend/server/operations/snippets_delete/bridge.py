"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/snippets_delete'
OUTBOUND_BRIDGES = ['db/snippets']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'snippets_delete', 'method': 'DELETE', 'path': '/api/snippets/{id}', 'action': 'delete_snippet', 'auth': 'required'}]
RULES = []
