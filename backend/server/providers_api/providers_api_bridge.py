# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/providers/:id', 'GET', 'get_provider')
    ctx.route('/providers', 'GET', 'list_providers')
    ctx.route('/providers/:id/bookings', 'GET', 'get_provider_bookings')
    ctx.route('/providers/:id/earnings', 'GET', 'get_provider_earnings')
    ctx.feeds('providers_api')
    ctx.validate({'action': {'type': 'string', 'required': False}})
    ctx.validate({'route_id': {'type': 'string', 'required': False}})
    ctx.validate({'provider_id': {'type': 'string', 'required': False}})
    ctx.validate({'providerId': {'type': 'string', 'required': False}})
    ctx.validate({'service_data': {'type': 'dict', 'required': False}})
    ctx.validate({'updates': {'type': 'dict', 'required': False}})
# <<< declare_bridge
