# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/bookings', 'POST', 'create_booking')
    ctx.route('/bookings', 'GET', 'get_bookings')
    ctx.route('/bookings/:id', 'PUT', 'update_booking')
    ctx.route('/bookings/:id', 'DELETE', 'cancel_booking')
    ctx.feeds('bookings_api')
    ctx.validate({'operation': {'type': 'string', 'required': True}})
    ctx.validate({'booking_id': {'type': 'string', 'required': False}})
    ctx.validate({'provider_id': {'type': 'string', 'required': False}})
    ctx.validate({'service_id': {'type': 'string', 'required': False}})
    ctx.validate({'user_id': {'type': 'string', 'required': False}})
    ctx.validate({'appointment_date': {'type': 'string', 'required': False}})
    ctx.validate({'appointment_time': {'type': 'string', 'required': False}})
    ctx.validate({'status': {'type': 'string', 'required': False}})
    ctx.validate({'user_role': {'type': 'string', 'required': False}})
# <<< declare_bridge
