# >>> declare_bridge
def declare_bridge(ctx):
    ctx.route('/payments/create-intent', 'POST', 'create_payment_intent')
    ctx.feeds('payments_api')
    ctx.validate({"path": "/payments/create-intent", "method": "POST", "body_schema": {"booking_id": {"required": True, "type": "string"}}, "auth_required": True})
    ctx.route('/payments/webhook', 'POST', 'stripe_webhook')
    ctx.feeds('payments_api')
    ctx.validate({"path": "/payments/webhook", "method": "POST", "headers": {"signature_header": {"required": True}}, "auth_required": True})
    ctx.route('/payments/:booking_id', 'GET', 'get_payment_by_booking')
    ctx.feeds('payments_api')
    ctx.validate({"path": "/payments/:booking_id", "method": "GET", "path_params": {"booking_id": {"required": True, "type": "string"}}, "auth_required": True})
# <<< declare_bridge
