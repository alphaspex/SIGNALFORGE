def handle(inputs, transport):
    issue_id = inputs.get("id")

    issue = transport["call_db"]("issues", "issues_get", {"id": issue_id})
    comments_resp = transport["call_db"]("issue_comments", "list_issue_comments", {"issue_id": issue_id})

    return {
        "issue": issue,
        "comments": comments_resp.get("comments", [])
    }
