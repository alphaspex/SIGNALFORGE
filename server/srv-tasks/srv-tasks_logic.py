# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'action': 'string', 'token': 'string?', 'task_id': 'string?', 'title': 'string?', 'description': 'string?', 'status': 'string?', 'priority': 'string?', 'project': 'string?', 'assignee': 'string?'})
    ctx.outputs({'ok': 'boolean', 'tasks': 'list?', 'task': 'dict?', 'projects': 'list?', 'activity': 'list?', 'error': 'string?'})
# <<< declare_contract

# >>> handle
def handle(inputs):
    if not hasattr(handle, '_tasks'):
        handle._projects = [{'id': 'proj-alpha', 'name': 'Alpha Project', 'description': 'Core product launch'}, {'id': 'proj-beta', 'name': 'Beta Project', 'description': 'Internal tooling and improvements'}]
        handle._activity = [{'id': 'act-1', 'user': 'alice', 'text': 'alice moved task-1 to in-progress', 'time': '2026-01-01T09:00:00Z'}, {'id': 'act-2', 'user': 'bob', 'text': 'bob completed task-3', 'time': '2026-01-01T10:30:00Z'}, {'id': 'act-3', 'user': 'carol', 'text': 'carol created task-5', 'time': '2026-01-01T11:15:00Z'}, {'id': 'act-4', 'user': 'alice', 'text': 'alice updated priority on task-2', 'time': '2026-01-01T12:00:00Z'}]
        handle._tasks = [
            {'id': 'task-1', 'title': 'Design landing page', 'description': 'Create hero section and call-to-action', 'status': 'in-progress', 'priority': 'high', 'project': 'proj-alpha', 'assignee': 'alice'},
            {'id': 'task-2', 'title': 'Fix login bug', 'description': 'Resolve session timeout on login', 'status': 'todo', 'priority': 'high', 'project': 'proj-alpha', 'assignee': 'bob'},
            {'id': 'task-3', 'title': 'Write API docs', 'description': 'Document all public endpoints', 'status': 'done', 'priority': 'medium', 'project': 'proj-alpha', 'assignee': 'carol'},
            {'id': 'task-4', 'title': 'Set up CI pipeline', 'description': 'Configure automated tests on push', 'status': 'todo', 'priority': 'medium', 'project': 'proj-beta', 'assignee': 'bob'},
            {'id': 'task-5', 'title': 'Review pull requests', 'description': 'Review open PRs for beta release', 'status': 'in-progress', 'priority': 'low', 'project': 'proj-beta', 'assignee': 'carol'},
            {'id': 'task-6', 'title': 'Release v1.0', 'description': 'Tag and publish first stable release', 'status': 'done', 'priority': 'high', 'project': 'proj-beta', 'assignee': 'alice'},
        ]
        handle._counter = [7]
    def copy_tasks():
        return [dict(t) for t in handle._tasks]
    def copy_projects():
        return [dict(p) for p in handle._projects]
    def copy_activity():
        return [dict(a) for a in handle._activity]
    action = inputs.get('action')
    if not action or not isinstance(action, str) or not action.strip():
        return {'ok': False, 'error': 'action is required'}
    action = action.strip().lower()
    if action == 'list':
        return {'ok': True, 'tasks': copy_tasks(), 'projects': copy_projects(), 'activity': copy_activity()}
    if action == 'create':
        title = inputs.get('title')
        if not title or not isinstance(title, str) or not title.strip():
            return {'ok': False, 'error': 'title is required to create a task'}
        new_id = 'task-' + str(handle._counter[0])
        handle._counter[0] += 1
        task = {'id': new_id, 'title': title.strip(), 'description': inputs.get('description') or '', 'status': inputs.get('status') or 'todo', 'priority': inputs.get('priority') or 'medium', 'project': inputs.get('project') or handle._projects[0]['id'], 'assignee': inputs.get('assignee') or ''}
        handle._tasks.append(task)
        handle._activity.insert(0, {'id': 'act-' + new_id, 'user': task['assignee'] or 'unknown', 'text': 'created ' + new_id + ': ' + task['title'], 'time': '2026-01-01T12:00:00Z'})
        return {'ok': True, 'task': dict(task), 'tasks': copy_tasks(), 'projects': copy_projects(), 'activity': copy_activity()}
    if action == 'update':
        task_id = inputs.get('task_id')
        if not task_id or not isinstance(task_id, str) or not task_id.strip():
            return {'ok': False, 'error': 'task_id is required to update a task'}
        found = None
        for t in handle._tasks:
            if t.get('id') == task_id.strip():
                found = t
                break
        if found is None:
            return {'ok': False, 'error': 'task not found: ' + task_id.strip()}
        for field in ('title', 'status', 'priority', 'description', 'assignee', 'project'):
            if inputs.get(field) is not None:
                val = inputs.get(field)
                if field == 'title' and isinstance(val, str) and not val.strip():
                    return {'ok': False, 'error': 'title must not be empty'}
                found[field] = val.strip() if isinstance(val, str) else val
        return {'ok': True, 'task': dict(found), 'tasks': copy_tasks(), 'projects': copy_projects(), 'activity': copy_activity()}
    return {'ok': False, 'error': 'unknown action: ' + action}
# <<< handle
