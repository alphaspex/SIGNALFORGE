import os


def handle(inputs, transport):
    action = transport.get("action")

    if action == "list_issue_comments":
        issue_id = inputs.get("issue_id")
        result = transport["call_db"]("issue_comments", "list_issue_comments", {"issue_id": issue_id})
        return {"comments": result.get("comments", [])}

    if action == "create_issue_comment":
        body = inputs.get("body")
        issue_id = inputs.get("issue_id")
        user_id = inputs.get("user_id")
        result = transport["call_db"](
            "issue_comments",
            "create_issue_comment",
            {"body": body, "issue_id": issue_id, "user_id": user_id},
        )
        return {
            "body": result.get("body"),
            "created_at": result.get("created_at"),
            "id": result.get("id"),
            "issue_id": result.get("issue_id"),
            "user_id": result.get("user_id"),
        }

    raise ValueError(f"Unknown action: {action}")
