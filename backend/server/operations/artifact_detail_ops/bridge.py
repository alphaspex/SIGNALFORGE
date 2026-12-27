FEEDS = "operations/artifact_detail_ops"

ROUTES = [
    {
        "route_id": "artifact_detail_ops.get_artifact",
        "method": "GET",
        "path": "/api/artifacts/{id}",
        "action": "get_artifact",
        "target": "db/artifacts",
        "inputs": {"id": "int"},
        "auth": "passcode",
    },
    {
        "route_id": "artifact_detail_ops.delete_artifact",
        "method": "DELETE",
        "path": "/api/artifacts/{id}",
        "action": "delete_artifact",
        "target": "db/artifacts",
        "inputs": {"id": "int"},
        "auth": "passcode",
    },
]

OUTBOUND_BRIDGES = [{'target': 'db/artifacts', 'actions': ['get_artifact', 'delete_artifact']}]

ALLOWED_CALLERS = ["frontend"]


def validate_positive_id(inputs, transport):
    try:
        value = int(inputs.get("id"))
    except Exception:
        return (False, "id must be int>0")
    if value <= 0:
        return (False, "id must be int>0")
    return (True, "")


RULES = [
    {
        "action": "get_artifact",
        "route_id": "artifact_detail_ops.get_artifact",
        "fn": "validate_positive_id",
        "id": "int>0 else 400",
        "missing": 404,
        "success_status": 200,
        "success_fields": ["id", "task_id", "name", "media_type", "size_bytes", "text_content", "created_at"],
    },
    {
        "action": "delete_artifact",
        "route_id": "artifact_detail_ops.delete_artifact",
        "fn": "validate_positive_id",
        "id": "int>0 else 400",
        "missing": 404,
        "success_status": 200,
        "success_fields": ["deleted", "id"],
    },
]
