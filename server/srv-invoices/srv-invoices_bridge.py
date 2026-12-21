# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.feeds('srv-invoices')
    ctx.route('/api/invoices', 'GET', 'invoices-list')
    ctx.route('/api/invoices', 'POST', 'invoices-create')
    ctx.route('/api/invoices/:invoice_id', 'PUT', 'invoices-update')
    ctx.validate({'field': 'actor_role', 'type': 'string', 'optional': True})
    ctx.validate({'field': 'amount', 'type': 'number', 'optional': True})
    ctx.validate({'field': 'customer_id', 'type': 'string', 'optional': True})
    ctx.validate({'field': 'due_date', 'type': 'string', 'optional': True})
    ctx.validate({'field': 'invoice_id', 'type': 'string', 'optional': True})
    ctx.validate({'field': 'status', 'type': 'string', 'optional': True})
    ctx.validate({'field': 'invoice_id', 'type': 'string', 'non_empty': True, 'route_id': 'invoices-update', 'source': 'path'})
# <<< declare_bridge
