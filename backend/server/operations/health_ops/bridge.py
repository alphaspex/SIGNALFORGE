"""Bridge for operations/health_ops.

Exposes exactly one HTTP route:
    GET /health -> get_health (no_auth, no_db)
returning {'status': 'ok'} with HTTP 200 via logic.py.
"""

ROUTES = [
    {
        "route_id": "health_ops.get_health",
        "method": "GET",
        "path": "/health",
        "action": "get_health",
        "auth": "no_auth",
        "rules": [
            {
                "action": "get_health",
                "route_id": "health_ops.get_health",
                "rules": ["no_auth", "no_db"],
            }
        ],
    }
]

OUTBOUND_BRIDGES = []

ALLOWED_CALLERS = ["*"]

RULES = [
    {
        "action": "get_health",
        "route_id": "health_ops.get_health",
        "rules": ["no_auth", "no_db"],
    }
]
