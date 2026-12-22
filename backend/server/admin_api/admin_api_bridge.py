# >>> declare_bridge
def declare_bridge(ctx):
    # Auth guard: verify admin role via auth_api when admin_user_id/token supplied; do not reject solely for missing admin_user_id/action (logic defaults to list/get)
    ctx.validate({"auth": "admin", "dependency": "auth_api", "optional": ["admin_user_id", "adminUserId", "action"]})

    # Users
    ctx.route('/admin/users', 'GET', 'admin_get_users')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "action": "string?"}})

    ctx.route('/admin/users/:id', 'PUT', 'admin_put_user')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "userId": "string?", "user_id": "string?", "role": "string?", "is_active": "boolean?", "isActive": "boolean?", "active": "boolean?", "status": "string?", "action": "string?"}})

    # Categories
    ctx.route('/admin/categories', 'GET', 'admin_get_categories')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "action": "string?"}})

    ctx.route('/admin/categories', 'POST', 'admin_post_category')
    ctx.validate({"body": {"admin_user_id": "string?", "adminUserId": "string?", "category_name": "string?", "categoryName": "string?", "name": "string?", "description": "string?", "is_active_category": "boolean?", "isActiveCategory": "boolean?", "action": "string?"}})

    ctx.route('/admin/categories/:id', 'PUT', 'admin_put_category')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "categoryId": "string?", "category_id": "string?", "category_name": "string?", "categoryName": "string?", "name": "string?", "description": "string?", "is_active_category": "boolean?", "isActiveCategory": "boolean?", "action": "string?"}})

    # Reviews
    ctx.route('/admin/reviews', 'GET', 'admin_get_reviews')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "action": "string?"}})

    ctx.route('/admin/reviews/:id', 'PUT', 'admin_put_review')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "review_id": "string?", "reviewId": "string?", "moderation_note": "string?", "moderationNote": "string?", "report_note": "string?", "reportNote": "string?", "status": "string?", "action": "string?"}})

    # Providers
    ctx.route('/admin/providers', 'GET', 'admin_get_providers')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "action": "string?"}})

    ctx.route('/admin/providers/:id', 'PUT', 'admin_put_provider')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "provider_id": "string?", "providerId": "string?", "provider_status": "string?", "providerStatus": "string?", "active": "boolean?", "isActive": "boolean?", "is_active": "boolean?", "status": "string?", "action": "string?"}})

    # Stats
    ctx.route('/admin/stats', 'GET', 'admin_get_stats')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "action": "string?"}})

    ctx.feeds('admin_api')
# <<< declare_bridge
