# >>> declare_bridge
def declare_bridge(ctx):
    # POST /payments/create-intent (create_payment_intent) - frontend: createPaymentIntentApi, Authorization: Bearer dynamic
    # Accept booking_id (string) OR bookingId (string alias) and optional amount (number); forward booking_id, bookingId, amount unchanged to logic handle() for normalization (do not strip amount/bookingId)
    ctx.route('/payments/create-intent', 'POST', 'create_payment_intent')
    ctx.feeds('payments_api')
    ctx.validate({"path": "/payments/create-intent", "method": "POST", "body_schema": {"booking_id": {"required": False, "type": "string", "note": "booking_id or bookingId required"}, "bookingId": {"required": False, "type": "string", "note": "alias for booking_id"}, "amount": {"required": False, "type": "number"}}, "auth_required": True})
    # POST /payments/webhook (stripe_webhook) - backend-only (Stripe webhook, no frontend pairing required)
    # Keep signature_header required and payload forwarding unchanged
    ctx.route('/payments/webhook', 'POST', 'stripe_webhook')
    ctx.feeds('payments_api')
    ctx.validate({"path": "/payments/webhook", "method": "POST", "headers": {"signature_header": {"required": True}}, "body_schema": {"payload": {"required": False, "type": "string"}}, "auth_required": True, "note": "backend-only, no frontend pairing required"})
    # GET /payments/:booking_id (get_payment_by_booking) - booking_id path param required string unchanged
    ctx.route('/payments/:booking_id', 'GET', 'get_payment_by_booking')
    ctx.feeds('payments_api')
    ctx.validate({"path": "/payments/:booking_id", "method": "GET", "path_params": {"booking_id": {"required": True, "type": "string"}}, "auth_required": True})
# <<< declare_bridge
