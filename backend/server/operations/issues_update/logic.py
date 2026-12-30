def handle(inputs, transport):
    issue_id = inputs["id"]
    actor_id = transport.get("session", {}).get("user_id")

    old_issue = transport["call_db"]("issues", "issues_get", {"id": issue_id})
    old_values = {
        "assignee_id": old_issue.get("assignee_id"),
        "description": old_issue.get("description"),
        "priority": old_issue.get("priority"),
        "status": old_issue.get("status"),
        "title": old_issue.get("title"),
    }

    updates = {}
    if "title" in inputs and inputs["title"] is not None:
        updates["title"] = inputs["title"]
    if "description" in inputs and inputs["description"] is not None:
        updates["description"] = inputs["description"]
    if "priority" in inputs and inputs["priority"] is not None:
        updates["priority"] = inputs["priority"]
    if "status" in inputs and inputs["status"] is not None:
        updates["status"] = inputs["status"]
    if "assignee_id" in inputs and inputs["assignee_id"] is not None:
        updates["assignee_id"] = inputs["assignee_id"]

    new_issue = transport["call_db"]("issues", "issues_update", {
        "id": issue_id,
        **updates,
    })

    new_values = {
        "assignee_id": new_issue.get("assignee_id"),
        "description": new_issue.get("description"),
        "priority": new_issue.get("priority"),
        "status": new_issue.get("status"),
        "title": new_issue.get("title"),
    }

    transport["call_db"]("issue_activity", "log_activity", {
        "action": "updated",
        "actor_id": actor_id,
        "issue_id": int(issue_id),
        "old_values": old_values,
        "new_values": new_values,
    })

    return new_issue
