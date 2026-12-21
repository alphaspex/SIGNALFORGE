# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.route('/api/reports', 'GET', 'reports-list')
    ctx.route('/api/reports', 'POST', 'reports-create')
    ctx.route('/api/reports/generate', 'POST', 'reports-generate')
    ctx.feeds('srv-reports')
# <<< declare_bridge
