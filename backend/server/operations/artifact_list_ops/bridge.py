FEEDS = 'operations/artifact_list_ops'

ROUTES = [
    {
        "route_id": "artifact_list_ops.list_artifacts",
        "method": "GET",
        "path": "/api/artifacts",
        "action": "list_artifacts",
        "auth": "passcode",
        "inputs": {
            "q": "string?",
            "task_id": "int?",
            "media_type": "string?",
            "page": "int?",
        },
    }
]

OUTBOUND_BRIDGES = [{'target': 'db/artifacts', 'actions': ['list_artifacts']}]

ALLOWED_CALLERS = ["frontend"]

RULES = [
    {"action": "list_artifacts", "auth": "passcode"},
    {"action": "list_artifacts", "fn": "validate_page"},
]


def validate_page(inputs, transport):
    if not isinstance(inputs, dict):
        return (True, "")
    page = inputs.get("page")
    if page is None:
        return (True, "")
    if isinstance(page, bool):
        return (False, "invalid page")
    if isinstance(page, float) and not page.is_integer():
        return (False, "invalid page")
    try:
        page_int = int(page)
    except (TypeError, ValueError):
        return (False, "invalid page")
    if page_int < 1:
        return (False, "invalid page")
    return (True, "")
