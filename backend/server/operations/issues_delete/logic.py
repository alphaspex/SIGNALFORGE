def handle(inputs, transport):
    issue_id = inputs.get("id")

    # Delete the issue
    transport["call_db"]("issues", "issues_delete", {"id": issue_id})

    # Log deletion activity; actor_id comes from session, not frontend payload
    session = transport.get("cookies", {}).get("session") or transport.get("headers", {}).get("session")
    actor_id = None
    if session:
        try:
            actor_id = int(session)
        except (TypeError, ValueError):
            actor_id = None

    transport["call_db"](
        "issue_activity",
        "log_activity",
        {
            "action": "delete",
            "actor_id": actor_id,
            "issue_id": int(issue_id),
            "new_values": None,
            "old_values": None,
        },
    )

    return {"deleted": True}
