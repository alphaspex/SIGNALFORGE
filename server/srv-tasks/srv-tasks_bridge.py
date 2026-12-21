# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.route('/api/tasks', 'GET', 'tasks-list')
    ctx.route('/api/tasks', 'POST', 'tasks-create')
    ctx.route('/api/tasks/:task_id', 'PUT', 'tasks-update')
    ctx.feeds('srv-tasks')
# <<< declare_bridge
