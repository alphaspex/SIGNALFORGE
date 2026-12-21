# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.route('/api/orders', 'GET', 'orders-list')
    ctx.route('/api/orders', 'POST', 'orders-create')
    ctx.route('/api/orders/:order_id', 'PUT', 'orders-update')
    ctx.feeds('srv-orders')
# <<< declare_bridge
