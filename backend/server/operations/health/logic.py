def handle(inputs, transport):
    transport = transport or {}
    call_db = transport.get("call_db") if isinstance(transport, dict) else None
    if callable(call_db):
        try:
            call_db("projects", "list_projects", {})
        except Exception:
            return {"status": "error"}
    return {"status": "ok"}
