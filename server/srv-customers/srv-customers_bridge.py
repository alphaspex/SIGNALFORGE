# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/api/customers', 'GET', 'customers-list')
    ctx.route('/api/customers', 'POST', 'customers-create')
    ctx.route('/api/customers/:customer_id', 'PUT', 'customers-update')
    ctx.feeds('srv-customers')
    ctx.validate({'route_id': 'customers-update', 'field': 'customer_id', 'source': 'path', 'required': True, 'non_empty': True, 'strip': True})
# <<< declare_bridge
