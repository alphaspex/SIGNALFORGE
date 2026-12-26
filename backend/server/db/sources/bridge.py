ALLOWED_CALLERS = ["operations.research_engine", "operations.dashboard"]
OUTBOUND_BRIDGES = []
ROUTES = [
    {
        "path": "/api/db/sources",
        "method": "POST",
        "route_id": "sources.create",
        "rules": [
            {"action": "create", "field": "company_id", "reference": "companies.id"},
            {"action": "create", "field": "url", "not_empty": True}
        ]
    },
    {
        "path": "/api/db/sources/{id}",
        "method": "GET",
        "route_id": "sources.read",
        "rules": []
    },
    {
        "path": "/api/db/sources/{id}",
        "method": "PUT",
        "route_id": "sources.update",
        "rules": [
            {"action": "update", "field": "company_id", "reference": "companies.id"},
            {"action": "update", "field": "url", "not_empty": True}
        ]
    },
    {
        "path": "/api/db/sources/{id}",
        "method": "DELETE",
        "route_id": "sources.delete",
        "rules": []
    },
    {
        "path": "/api/db/sources",
        "method": "GET",
        "route_id": "sources.list",
        "rules": []
    }
]
RULES = [
    {"action": "create", "field": "company_id", "reference": "companies.id"},
    {"action": "create", "field": "url", "not_empty": True},
    {"action": "update", "field": "company_id", "reference": "companies.id"},
    {"action": "update", "field": "url", "not_empty": True}
]
