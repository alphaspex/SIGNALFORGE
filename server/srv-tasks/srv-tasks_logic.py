import hmac
import hashlib
import base64

# >>> declare_contract
def declare_contract(ctx):
    ctx.inputs({'action': 'string', 'token': 'string?', 'task_id': 'string?', 'title': 'string?', 'description': 'string?', 'status': 'string?', 'priority': 'string?', 'project': 'string?', 'assignee': 'string?'})
    ctx.outputs({'ok': 'boolean', 'tasks': 'list?', 'task': 'dict?', 'projects': 'list?', 'activity': 'list?', 'error': 'string?'})
    ctx.uses('hmac')
    ctx.uses('hashlib')
    ctx.uses('base64')
# <<< declare_contract

# >>> handle
def handle(inputs):
    FLOWBOARD_TOKEN_SECRET = 'flowboard-dev-secret-v1'
    token = inputs.get('token') if isinstance(inputs, dict) else None
    if not token or not isinstance(token, str) or not token.strip():
        return {'ok': False, 'error': 'Unauthorized'}
    parts = token.strip().split('.')
    if len(parts) != 2:
        return {'ok': False, 'error': 'Unauthorized'}
    payload, sig = parts
    if not payload or not sig:
        return {'ok': False, 'error': 'Unauthorized'}
    try:
        padded = payload + '=' * (-len(payload) % 4)
        decoded_email = base64.urlsafe_b64decode(padded.encode()).decode('utf-8')
    except Exception:
        return {'ok': False, 'error': 'Unauthorized'}
    if not decoded_email or not decoded_email.strip() or '@' not in decoded_email or ' ' in decoded_email.strip():
        return {'ok': False, 'error': 'Unauthorized'}
    try:
        expected = hmac.new(FLOWBOARD_TOKEN_SECRET.encode(), decoded_email.encode(), hashlib.sha256).hexdigest()
        sig_ok = hmac.compare_digest(expected, sig)
    except Exception:
        return {'ok': False, 'error': 'Unauthorized'}
    if not sig_ok:
        return {'ok': False, 'error': 'Unauthorized'}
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
        for field in ('title', 'description', 'status', 'priority', 'project', 'assignee'):
            val = inputs.get(field)
            if val is None:
                continue
            if isinstance(val, str) and val.strip():
                found[field] = val.strip()
        return {'ok': True, 'task': dict(found), 'tasks': copy_tasks(), 'projects': copy_projects(), 'activity': copy_activity()}
    return {'ok': False, 'error': 'unknown action: ' + action}
# <<< handle
