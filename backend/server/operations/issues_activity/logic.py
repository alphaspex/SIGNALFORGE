def handle(inputs, transport):
    issue_id = inputs["issue_id"]
    result = transport["call_db"]("issue_activity", "list_activity", {"issue_id": issue_id})
    return {"items": result["items"]}
