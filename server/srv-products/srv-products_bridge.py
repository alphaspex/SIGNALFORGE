# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.feeds('srv-products')
    ctx.route('/api/products', 'GET', 'products-list')
    ctx.route('/api/products', 'POST', 'products-create')
    ctx.route('/api/products/:product_id', 'PUT', 'products-update')
    ctx.validate({'field': 'price', 'type': 'number', 'required': False})
    ctx.validate({'field': 'actor_role', 'type': 'string', 'required': False})
    ctx.validate({'field': 'name', 'type': 'string', 'required': False})
    ctx.validate({'field': 'product_id', 'type': 'string', 'required': False})
    ctx.validate({'field': 'status', 'type': 'string', 'required': False})
# <<< declare_bridge
