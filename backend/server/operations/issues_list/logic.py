def handle(inputs, transport):
    payload = {}
    for key in ("limit", "offset", "priority", "project_id", "search", "status"):
        if key in inputs and inputs[key] is not None:
            payload[key] = inputs[key]
    result = transport["call_db"]("issues", "issues_list", payload)
    return {
        "items": result["items"],
        "total": result["total"]
    }
