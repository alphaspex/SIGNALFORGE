from datetime import datetime, timezone


def handle(inputs, transport):
    session_token = inputs.get("session_token")

    if session_token:
        transport["call_db"]("sessions", "session_get_by_token", {"token_hash": session_token})

    projects = transport["call_db"]("projects", "projects_list", {})

    return {"projects": projects}
