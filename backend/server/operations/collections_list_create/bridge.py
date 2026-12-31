"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/collections_list_create'
OUTBOUND_BRIDGES = ['db/collections', 'db/snippets']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'collections_list', 'method': 'GET', 'path': '/api/collections', 'action': 'list_collections', 'auth': 'required'}, {'route_id': 'collections_create', 'method': 'POST', 'path': '/api/collections', 'action': 'create_collection', 'auth': 'required'}]
RULES = []
