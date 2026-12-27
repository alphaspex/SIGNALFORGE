"""Health check operation for TitanKron.

Provides a single unauthenticated health endpoint that reports
service liveness without touching any database tables or
calling any downstream services.
"""

ROUTES = [
    {
        "route_id": "health_ops.get_health",
        "method": "GET",
        "path": "/health",
        "action": "get_health",
    }
]

OUTBOUND_BRIDGES = []

ALLOWED_CALLERS = ["*"]

RULES = ["no_auth", "no_db"]


def handle(inputs, transport):
    """Dispatch incoming actions for health_ops.

    Args:
        inputs: Request payload dict (may be empty).
        transport: Transport context dict containing the action.

    Returns:
        {'status': 'ok'} for get_health, otherwise an error dict.
    """
    inputs = inputs or {}
    transport = transport or {}
    action = transport.get("action") or inputs.get("action")
    if action == "get_health":
        return {"status": "ok"}
    return {"error": "unknown_action", "action": action}
