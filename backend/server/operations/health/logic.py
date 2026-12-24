def handle(inputs, transport):
    # Health check: no auth, no DB calls, no raw SQL.
    # Must succeed even if transport/DB are unavailable.
    try:
        action = None
        if isinstance(inputs, dict):
            action = inputs.get('action')
        if isinstance(transport, dict):
            action = transport.get('action') or action
    except Exception:
        action = None
    # Default and health_check both return ok; unknown actions also return ok
    # for this liveness endpoint to avoid spurious failures.
    return {"status": "ok", "ok": True}
