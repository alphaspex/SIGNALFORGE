# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.feeds('srv-dashboard')
    ctx.route('/api/dashboard/summary', 'GET', 'dashboard-summary')
    ctx.route('/api/dashboard/search', 'GET', 'dashboard-search')
    ctx.validate({'field': 'actor_role', 'type': 'string', 'required': False})
    ctx.validate({'field': 'query', 'type': 'string', 'required': False})
    ctx.validate({'field': 'status', 'type': 'string', 'required': False})
# <<< declare_bridge
