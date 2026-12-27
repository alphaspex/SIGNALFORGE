ROUTES = [
    {
        "route_id": "note_write_ops.create_note",
        "method": "POST",
        "path": "/api/notes",
        "action": "create_note",
        "auth": "passcode",
        "feeds": "operations/note_write_ops",
        "inputs": {"title": "string", "body": "string?", "tags": "list?", "pinned": "boolean?"},
        "outputs": {"status_code": "int", "note": "dict?", "error": "string?"},
    },
    {
        "route_id": "note_write_ops.update_note",
        "method": "PUT",
        "path": "/api/notes/{id}",
        "action": "update_note",
        "auth": "passcode",
        "feeds": "operations/note_write_ops",
        "inputs": {"id": "int", "title": "string?", "body": "string?", "tags": "list?", "pinned": "boolean?"},
        "outputs": {"status_code": "int", "note": "dict?", "error": "string?"},
    },
]

OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['count_notes', 'create_note', 'get_note', 'update_note']}]

ALLOWED_CALLERS = ["frontend"]


def _validate_tags(tags):
    if not isinstance(tags, list):
        return False, "tags must be a list"
    if len(tags) > 20:
        return False, "tags must contain at most 20 items"
    for tag in tags:
        if not isinstance(tag, str):
            return False, "each tag must be a string"
        trimmed = tag.strip()
        if not trimmed:
            return False, "each tag must be non-empty"
        if len(trimmed) > 50:
            return False, "each tag must be at most 50 characters"
    return True, ""


def _validate_title(title):
    if not isinstance(title, str):
        return False, "title must be a string"
    trimmed = title.strip()
    if not trimmed:
        return False, "title is required"
    if len(trimmed) > 500:
        return False, "title must be at most 500 characters"
    return True, ""


def _validate_body(body):
    if not isinstance(body, str):
        return False, "body must be a string"
    if len(body) > 100000:
        return False, "body must be at most 100000 characters"
    return True, ""


def validate_create_note(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    if "title" not in inputs or inputs.get("title") is None:
        return False, "title is required"
    ok, err = _validate_title(inputs.get("title"))
    if not ok:
        return False, err
    inputs["title"] = inputs["title"].strip()
    if "body" in inputs and inputs.get("body") is not None:
        ok, err = _validate_body(inputs.get("body"))
        if not ok:
            return False, err
    else:
        inputs["body"] = ""
    if "tags" in inputs and inputs.get("tags") is not None:
        ok, err = _validate_tags(inputs.get("tags"))
        if not ok:
            return False, err
        inputs["tags"] = [tag.strip() for tag in inputs["tags"]]
    else:
        inputs["tags"] = []
    if "pinned" in inputs and inputs.get("pinned") is not None:
        if not isinstance(inputs.get("pinned"), bool):
            return False, "pinned must be a boolean"
    else:
        inputs["pinned"] = False
    return True, ""


def validate_update_note(inputs, transport):
    if not isinstance(inputs, dict):
        return False, "inputs must be an object"
    note_id = inputs.get("id")
    if isinstance(note_id, bool) or not isinstance(note_id, int):
        return False, "id is required and must be an integer"
    if "title" in inputs and inputs.get("title") is not None:
        ok, err = _validate_title(inputs.get("title"))
        if not ok:
            return False, err
        inputs["title"] = inputs["title"].strip()
    if "body" in inputs and inputs.get("body") is not None:
        ok, err = _validate_body(inputs.get("body"))
        if not ok:
            return False, err
    if "tags" in inputs and inputs.get("tags") is not None:
        ok, err = _validate_tags(inputs.get("tags"))
        if not ok:
            return False, err
        inputs["tags"] = [tag.strip() for tag in inputs["tags"]]
    if "pinned" in inputs and inputs.get("pinned") is not None:
        if not isinstance(inputs.get("pinned"), bool):
            return False, "pinned must be a boolean"
    return True, ""


RULES = [
    {
        "action": "create_note",
        "route_id": "note_write_ops.create_note",
        "auth": "passcode",
        "fn": "validate_create_note",
        "title": {"required": True, "trimmed": True, "non_empty": True, "max_length": 500},
        "body": {"required": False, "max_length": 100000, "default": ""},
        "tags": {"required": False, "max_items": 20, "item_max_length": 50, "trimmed": True},
        "pinned": {"required": False, "type": "boolean", "default": False},
        "count_check": {"action": "count_notes", "max_count": 2000, "on_exceed_status": 400},
        "success_status": 201,
    },
    {
        "action": "update_note",
        "route_id": "note_write_ops.update_note",
        "auth": "passcode",
        "fn": "validate_update_note",
        "id": {"required": True, "type": "int", "from": "path"},
        "title": {"required": False, "trimmed": True, "non_empty": True, "max_length": 500},
        "body": {"required": False, "max_length": 100000},
        "tags": {"required": False, "max_items": 20, "item_max_length": 50, "trimmed": True},
        "pinned": {"required": False, "type": "boolean"},
        "exists_check": {"action": "get_note", "on_missing_status": 404},
        "updated_at": "now",
        "success_status": 200,
    },
]
