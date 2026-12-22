# >>> declare_bridge
def declare_bridge(ctx):
    # Auth guard: verify admin role via auth_api before any admin operation
    ctx.validate({"auth": "admin", "dependency": "auth_api"})

    # Users
    ctx.route('/admin/users', 'GET', 'admin_get_users')
    ctx.validate({"query": {"admin_user_id": "string"}})

    ctx.route('/admin/users/:id', 'PUT', 'admin_put_user')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string", "role": "string", "is_active": "boolean", "status": "string"}})

    # Categories
    ctx.route('/admin/categories', 'GET', 'admin_get_categories')
    ctx.validate({"query": {"admin_user_id": "string"}})

    ctx.route('/admin/categories', 'POST', 'admin_post_category')
    ctx.validate({"body": {"admin_user_id": "string", "category_name": "string", "description": "string", "is_active_category": "boolean"}})

    ctx.route('/admin/categories/:id', 'PUT', 'admin_put_category')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string", "category_name": "string", "description": "string", "is_active_category": "boolean"}})

    # Reviews
    ctx.route('/admin/reviews', 'GET', 'admin_get_reviews')
    ctx.validate({"query": {"admin_user_id": "string"}})

    ctx.route('/admin/reviews/:id', 'PUT', 'admin_put_review')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string", "review_id": "string", "moderation_note": "string", "status": "string"}})

    # Providers
    ctx.route('/admin/providers', 'GET', 'admin_get_providers')
    ctx.validate({"query": {"admin_user_id": "string"}})

    ctx.route('/admin/providers/:id', 'PUT', 'admin_put_provider')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string", "provider_id": "string", "provider_status": "string"}})

    # Stats
    ctx.route('/admin/stats', 'GET', 'admin_get_stats')
    ctx.validate({"query": {"admin_user_id": "string"}})

    ctx.feeds('admin_api')
# <<< declare_bridge
