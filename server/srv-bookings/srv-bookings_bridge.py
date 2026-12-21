# >>> declare_bridge
def declare_bridge(ctx):
    ctx.uses('json')
    ctx.route('/api/bookings', 'GET', 'bookings-list')
    ctx.route('/api/bookings', 'POST', 'bookings-create')
    ctx.route('/api/bookings/:booking_id', 'PUT', 'bookings-update')
    ctx.feeds('srv-bookings')
    ctx.validate({'field': 'actor_role', 'type': 'string', 'required': False})
    ctx.validate({'field': 'booking_id', 'type': 'string', 'required': False})
    ctx.validate({'field': 'customer_id', 'type': 'string', 'required': False})
    ctx.validate({'field': 'title', 'type': 'string', 'required': False})
    ctx.validate({'field': 'status', 'type': 'string', 'required': False})
    ctx.validate({'field': 'date', 'type': 'string', 'required': False})
    ctx.validate({'field': 'booking_id', 'type': 'string', 'required': True, 'non_empty': True, 'route_id': 'bookings-update'})
# <<< declare_bridge
