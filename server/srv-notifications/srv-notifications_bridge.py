# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.feeds('srv-notifications')
    ctx.route('/api/notifications', 'GET', 'notifications-list')
    ctx.route('/api/notifications', 'POST', 'notifications-create')
    ctx.route('/api/notifications/:notification_id', 'PUT', 'notifications-update')
    ctx.validate({'route_id': 'notifications-list', 'fields': {'actor_role': {'type': 'string', 'required': False}, 'due_date': {'type': 'string', 'required': False}, 'message': {'type': 'string', 'required': False}, 'notification_id': {'type': 'string', 'required': False}, 'status': {'type': 'string', 'required': False}, 'title': {'type': 'string', 'required': False}}, 'allow_null_optional': True})
    ctx.validate({'route_id': 'notifications-create', 'fields': {'actor_role': {'type': 'string', 'required': False}, 'due_date': {'type': 'string', 'required': False}, 'message': {'type': 'string', 'required': False}, 'notification_id': {'type': 'string', 'required': False}, 'status': {'type': 'string', 'required': False}, 'title': {'type': 'string', 'required': False}}, 'allow_null_optional': True})
    ctx.validate({'route_id': 'notifications-update', 'fields': {'notification_id': {'type': 'string', 'required': True, 'non_empty': True, 'source': 'path', 'path_precedence': True}, 'actor_role': {'type': 'string', 'required': False}, 'due_date': {'type': 'string', 'required': False}, 'message': {'type': 'string', 'required': False}, 'status': {'type': 'string', 'required': False}, 'title': {'type': 'string', 'required': False}}, 'allow_null_optional': True})
# <<< declare_bridge
