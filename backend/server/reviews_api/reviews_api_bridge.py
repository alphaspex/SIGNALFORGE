# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/reviews', 'GET', 'get_reviews')
    ctx.route('/reviews', 'POST', 'create_review')
    ctx.route('/reviews/:id', 'PUT', 'update_review')
    ctx.route('/reviews/:id', 'DELETE', 'delete_review')
    ctx.feeds('reviews_api')
    ctx.validate({'path': '/reviews', 'method': 'GET', 'required': ['service_id'], 'optional': ['operation'], 'types': {'operation': 'string', 'service_id': 'string'}, 'mapper': {'serviceId': 'service_id'}, 'operation': 'get', 'default_operation': 'get', 'defaults': {'operation': 'get'}})
    ctx.validate({'path': '/reviews', 'method': 'POST', 'required': ['service_id', 'customer_id', 'rating', 'comment'], 'optional': ['operation'], 'types': {'operation': 'string', 'service_id': 'string', 'customer_id': 'string', 'rating': 'int', 'comment': 'string'}, 'ranges': {'rating': {'min': 1, 'max': 5}}, 'mapper': {'serviceId': 'service_id', 'customerId': 'customer_id', 'rating': 'rating', 'comment': 'comment'}, 'operation': 'create', 'default_operation': 'create', 'defaults': {'operation': 'create'}})
    ctx.validate({'path': '/reviews/:id', 'method': 'PUT', 'required': ['review_id', 'rating', 'comment'], 'optional': ['operation'], 'types': {'operation': 'string', 'review_id': 'string', 'rating': 'int', 'comment': 'string'}, 'ranges': {'rating': {'min': 1, 'max': 5}}, 'mapper': {'reviewId': 'review_id', 'path_id': 'review_id', 'rating': 'rating', 'comment': 'comment'}, 'operation': 'update', 'default_operation': 'update', 'defaults': {'operation': 'update'}})
    ctx.validate({'path': '/reviews/:id', 'method': 'DELETE', 'required': ['review_id'], 'optional': ['operation'], 'types': {'operation': 'string', 'review_id': 'string'}, 'mapper': {'reviewId': 'review_id', 'path_id': 'review_id'}, 'operation': 'delete', 'default_operation': 'delete', 'defaults': {'operation': 'delete'}})
# <<< declare_bridge
