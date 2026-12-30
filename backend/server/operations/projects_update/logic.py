def handle(inputs, transport):
    project_id = inputs.get("id")
    if project_id is None:
        raise ValueError("id is required")

    update_fields = {}
    if "name" in inputs and inputs["name"] is not None:
        update_fields["name"] = inputs["name"]
    if "description" in inputs and inputs["description"] is not None:
        update_fields["description"] = inputs["description"]
    if "owner_id" in inputs and inputs["owner_id"] is not None:
        update_fields["owner_id"] = inputs["owner_id"]

    if not update_fields:
        raise ValueError("At least one of name, description, or owner_id must be provided")

    existing = transport["call_db"]("projects", "projects_get", {"id": project_id})
    if not existing:
        raise ValueError(f"Project {project_id} not found")

    payload = {"id": project_id}
    payload.update(update_fields)
    project = transport["call_db"]("projects", "projects_update", payload)
    return {"project": project}
