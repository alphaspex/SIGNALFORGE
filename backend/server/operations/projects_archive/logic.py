def handle(inputs, transport):
    pid = inputs["id"]
    transport["call_db"]("projects", "projects_archive", {"id": pid})
    return {"ok": True}
