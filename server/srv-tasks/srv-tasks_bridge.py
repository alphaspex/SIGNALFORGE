# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/api/tasks/list', 'POST', 'tasks-list')
    ctx.route('/api/tasks/create', 'POST', 'tasks-create')
    ctx.route('/api/tasks/update', 'POST', 'tasks-update')
    ctx.feeds('srv-tasks')
    ctx.validate({'field': 'token', 'type': 'string', 'required': False})
    ctx.validate({'field': 'title', 'type': 'string', 'required': False})
    ctx.validate({'field': 'task_id', 'type': 'string', 'required': False})
    ctx.validate({'field': 'description', 'type': 'string', 'required': False})
    ctx.validate({'field': 'status', 'type': 'string', 'required': False})
    ctx.validate({'field': 'priority', 'type': 'string', 'required': False})
    ctx.validate({'field': 'project', 'type': 'string', 'required': False})
    ctx.validate({'field': 'assignee', 'type': 'string', 'required': False})
# <<< declare_bridge
