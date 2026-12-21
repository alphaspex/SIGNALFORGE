# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.route('/api/customers', 'GET', 'customers-list')
    ctx.route('/api/customers', 'POST', 'customers-create')
    ctx.route('/api/customers/:customer_id', 'PUT', 'customers-update')
    ctx.feeds('srv-customers')
# <<< declare_bridge
