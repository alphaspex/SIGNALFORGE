"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/collections_delete'
OUTBOUND_BRIDGES = ['db/collections', 'db/snippets']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'collections_delete', 'method': 'DELETE', 'path': '/api/collections/{id}', 'action': 'delete_collection', 'auth': 'required'}]
RULES = []
