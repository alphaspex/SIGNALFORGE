import os


def handle(inputs, transport):
    token = None
    auth_header = transport.get("headers", {}).get("authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()

    if not token:
        return {"ok": False}

    result = transport["call_db"]("sessions", "session_delete", {"id": token})
    return {"ok": bool(result.get("deleted", False))}
