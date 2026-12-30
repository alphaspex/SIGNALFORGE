"""Auto-generated deterministic TitanKron bridge from Plan 0 locked routes.json.
Do not edit manually — put optional custom firewall rules in safety.py.
"""

FEEDS = 'operations/issues_comments'
OUTBOUND_BRIDGES = ['db/issue_comments']
ALLOWED_CALLERS = ['operations/issues_comments', 'operations/issues_get']
ROUTES = [{'route_id': 'issues_comments_list', 'method': 'GET', 'path': '/issues/{id}/comments', 'action': 'list_issue_comments', 'auth': 'session'}, {'route_id': 'issues_comments_create', 'method': 'POST', 'path': '/issues/{id}/comments', 'action': 'create_issue_comment', 'auth': 'session'}]
RULES = []
