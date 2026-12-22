# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/reviews', 'GET', 'get_reviews')
    ctx.route('/reviews', 'POST', 'create_review')
    ctx.route('/reviews/:id', 'PUT', 'update_review')
    ctx.route('/reviews/:id', 'DELETE', 'delete_review')
    ctx.feeds('reviews_api')
    ctx.validate({'path': '/reviews', 'method': 'GET', 'required': ['operation', 'service_id'], 'types': {'operation': 'string', 'service_id': 'string'}})
    ctx.validate({'path': '/reviews', 'method': 'POST', 'required': ['operation', 'service_id', 'customer_id', 'rating', 'comment'], 'types': {'operation': 'string', 'service_id': 'string', 'customer_id': 'string', 'rating': 'int', 'comment': 'string'}, 'ranges': {'rating': {'min': 1, 'max': 5}}})
    ctx.validate({'path': '/reviews/:id', 'method': 'PUT', 'required': ['operation', 'review_id', 'rating', 'comment'], 'types': {'operation': 'string', 'review_id': 'string', 'rating': 'int', 'comment': 'string'}, 'ranges': {'rating': {'min': 1, 'max': 5}}})
    ctx.validate({'path': '/reviews/:id', 'method': 'DELETE', 'required': ['operation', 'review_id'], 'types': {'operation': 'string', 'review_id': 'string'}})
# <<< declare_bridge
