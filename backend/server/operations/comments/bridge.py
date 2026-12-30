"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/comments'
OUTBOUND_BRIDGES = ['db/activity_log', 'db/issue_comments', 'operations/auth']
ALLOWED_CALLERS = []
ROUTES = [{'route_id': 'comments_list', 'method': 'GET', 'path': '/api/issues/{issue_id}/comments', 'action': 'comments_list', 'auth': 'required'}, {'route_id': 'comments_create', 'method': 'POST', 'path': '/api/issues/{issue_id}/comments', 'action': 'comments_create', 'auth': 'required'}]
RULES = []
