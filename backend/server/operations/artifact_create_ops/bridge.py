ROUTES = [
    {
        "route_id": "artifact_create_ops.create_artifact",
        "method": "POST",
        "path": "/api/artifacts",
        "action": "create_artifact",
        "feeds": "operations/artifact_create_ops",
        "auth": "passcode",
        "inputs": {
            "task_id": "int?",
            "name": "string",
            "media_type": "string?",
            "text_content": "string",
        },
        "outputs": {
            "status_code": "int",
            "id": "int?",
            "task_id": "int?",
            "name": "string?",
            "media_type": "string?",
            "size_bytes": "int?",
            "created_at": "string?",
            "text_content": "string?",
            "artifact": "dict?",
            "error": "string?",
        },
    }
]

OUTBOUND_BRIDGES = [{'target': 'db/artifacts', 'actions': ['count_artifacts', 'create_artifact']}, {'target': 'db/tasks', 'actions': ['get_task']}]

ALLOWED_CALLERS = ["frontend"]

RULES = {
    "create_artifact": {
        "auth": "passcode",
        "inputs": {
            "task_id": "int?",
            "name": "string",
            "media_type": "string?",
            "text_content": "string",
        },
        "name_max": 500,
        "media_type_max": 200,
        "media_type_default": "text/plain",
        "max_bytes": 1048576,
        "max_artifacts": 2000,
        "unknown_task_status": 400,
        "too_large_status": 413,
    }
}
