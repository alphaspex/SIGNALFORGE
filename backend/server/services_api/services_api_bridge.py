# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/services', 'GET', 'list_services')
    ctx.route('/services/:id', 'GET', 'get_service')
    ctx.route('/services', 'POST', 'create_service')
    ctx.route('/services/:id', 'PUT', 'update_service')
    ctx.route('/services/:id', 'DELETE', 'delete_service')
    ctx.feeds('services_api')
    ctx.validate({'path': '/services', 'method': 'GET', 'query_filters': ['category', 'location', 'maxPrice', 'price'], 'query': {'category': {'type': 'string', 'required': False}, 'location': {'type': 'string', 'required': False}, 'maxPrice': {'type': 'number', 'required': False}, 'price': {'type': 'number', 'required': False}}})
    ctx.validate({'path': '/services/:id', 'method': 'GET', 'param': 'id', 'type': 'string', 'required': True, 'query': {'serviceId': {'type': 'string', 'required': False}, 'service_id': {'type': 'string', 'required': False}}, 'body': {'serviceId': {'type': 'string', 'required': False}, 'service_id': {'type': 'string', 'required': False}}})
    ctx.validate({'path': '/services', 'method': 'POST', 'auth_required': True, 'body': {'operation': {'type': 'string', 'required': False}, 'payload': {'type': 'dict', 'required': False}, 'provider_id': {'type': 'string', 'required': False}, 'service_id': {'type': 'string', 'required': False}, 'filters': {'type': 'dict', 'required': False}, 'category': {'type': 'string', 'required': False}, 'location': {'type': 'string', 'required': False}, 'maxPrice': {'type': 'number', 'required': False}}})
    ctx.validate({'path': '/services/:id', 'method': 'PUT', 'auth_required': True, 'param': 'id', 'type': 'string', 'required': True, 'body': {'operation': {'type': 'string', 'required': False}, 'payload': {'type': 'dict', 'required': False}, 'provider_id': {'type': 'string', 'required': False}, 'service_id': {'type': 'string', 'required': False}, 'serviceId': {'type': 'string', 'required': False}, 'filters': {'type': 'dict', 'required': False}, 'category': {'type': 'string', 'required': False}, 'location': {'type': 'string', 'required': False}, 'maxPrice': {'type': 'number', 'required': False}}})
    ctx.validate({'path': '/services/:id', 'method': 'DELETE', 'auth_required': True, 'param': 'id', 'type': 'string', 'required': True, 'query': {'serviceId': {'type': 'string', 'required': False}, 'service_id': {'type': 'string', 'required': False}}, 'body': {'serviceId': {'type': 'string', 'required': False}, 'service_id': {'type': 'string', 'required': False}}})
# <<< declare_bridge
