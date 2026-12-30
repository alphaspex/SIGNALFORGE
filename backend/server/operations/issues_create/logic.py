def handle(inputs, transport):
    issue = transport['call_db']('issues', 'issues_create', {
        'assignee_id': inputs.get('assignee_id'),
        'description': inputs.get('description'),
        'priority': inputs.get('priority'),
        'project_id': inputs.get('project_id'),
        'status': inputs.get('status'),
        'title': inputs.get('title'),
    })

    actor_id = None
    cookies = transport.get('cookies') or {}
    sid = cookies.get('sid')
    if sid:
        try:
            actor_id = int(sid)
        except (TypeError, ValueError):
            actor_id = None

    transport['call_db']('issue_activity', 'log_activity', {
        'action': 'create',
        'actor_id': actor_id,
        'issue_id': int(issue['id']),
        'new_values': {
            'assignee_id': issue.get('assignee_id'),
            'description': issue.get('description'),
            'priority': issue.get('priority'),
            'project_id': issue.get('project_id'),
            'status': issue.get('status'),
            'title': issue.get('title'),
        },
        'old_values': None,
    })

    return issue
