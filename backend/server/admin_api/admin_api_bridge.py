# >>> declare_bridge
def declare_bridge(ctx):
    # Mandatory admin guard on ALL routes: auth_api must verify admin role.
    # If no admin_user_id/adminUserId and no valid admin token/role via auth_api:
    #   error 'unauthorized' -> HTTP 401, error 'forbidden' -> HTTP 403,
    #   body {success:false,data:null,error:<same>}; logic success path is NOT invoked.
    # When logic returns success:false with unauthorized/forbidden, map to 401/403 (not 200).
    # Anonymous GET list routes must also return 401/403, never 200 success:true.
    ctx.validate({"auth": "admin", "dependency": "auth_api", "required": True, "unauthorized": 401, "forbidden": 403})

    # Users
    ctx.route('/admin/users', 'GET', 'admin_get_users')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "action": "string?"}})

    ctx.route('/admin/users/:id', 'PUT', 'admin_put_user')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "userId": "string?", "user_id": "string?", "role": "string?", "is_active": "boolean?", "isActive": "boolean?", "active": "boolean?", "status": "string?", "email": "string?", "action": "string?"}})

    # Categories
    ctx.route('/admin/categories', 'GET', 'admin_get_categories')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "action": "string?"}})

    ctx.route('/admin/categories', 'POST', 'admin_post_category')
    ctx.validate({"body": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "category_name": "string?", "categoryName": "string?", "name": "string?", "description": "string?", "is_active_category": "boolean?", "isActiveCategory": "boolean?", "action": "string?"}})

    ctx.route('/admin/categories/:id', 'PUT', 'admin_put_category')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "categoryId": "string?", "category_id": "string?", "category_name": "string?", "categoryName": "string?", "name": "string?", "description": "string?", "is_active_category": "boolean?", "isActiveCategory": "boolean?", "action": "string?"}})

    # Reviews
    ctx.route('/admin/reviews', 'GET', 'admin_get_reviews')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "action": "string?"}})

    ctx.route('/admin/reviews/:id', 'PUT', 'admin_put_review')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "review_id": "string?", "reviewId": "string?", "moderation_note": "string?", "moderationNote": "string?", "report_note": "string?", "report_note": "string?", "status": "string?", "action": "string?"}})

    # Providers
    ctx.route('/admin/providers', 'GET', 'admin_get_providers')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "action": "string?"}})

    ctx.route('/admin/providers/:id', 'PUT', 'admin_put_provider')
    ctx.validate({"path": {"id": "string"}, "body": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "provider_id": "string?", "providerId": "string?", "provider_status": "string?", "providerStatus": "string?", "active": "boolean?", "isActive": "boolean?", "is_active": "boolean?", "status": "string?", "action": "string?"}})

    # Stats
    ctx.route('/admin/stats', 'GET', 'admin_get_stats')
    ctx.validate({"query": {"admin_user_id": "string?", "adminUserId": "string?", "admin_token": "string?", "token": "string?", "action": "string?"}})

    ctx.feeds('admin_api')
# <<< declare_bridge
