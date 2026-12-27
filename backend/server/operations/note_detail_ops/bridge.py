FEEDS = "operations/note_detail_ops"

ALLOWED_CALLERS = ["frontend"]

OUTBOUND_BRIDGES = [{'target': 'db/notes', 'actions': ['get_note', 'delete_note']}]


def validate_note_id(inputs, transport):
    note_id = inputs.get("id") if isinstance(inputs, dict) else None
    if isinstance(note_id, bool) or not isinstance(note_id, int) or note_id <= 0:
        return (False, "id must be a positive integer")
    return (True, "")


ROUTES = [
    {
        "route_id": "note_detail_ops.get_note",
        "method": "GET",
        "path": "/api/notes/{id}",
        "action": "get_note",
        "target": "db/notes",
        "target_action": "get_note",
        "inputs": {"id": "int"},
        "auth": "passcode",
        "rules": [{"fn": "validate_note_id"}],
    },
    {
        "route_id": "note_detail_ops.delete_note",
        "method": "DELETE",
        "path": "/api/notes/{id}",
        "action": "delete_note",
        "target": "db/notes",
        "target_action": "delete_note",
        "inputs": {"id": "int"},
        "auth": "passcode",
        "rules": [{"fn": "validate_note_id"}],
    },
]

RULES = [
    {"action": "get_note", "route_id": "note_detail_ops.get_note", "fn": "validate_note_id"},
    {"action": "get_note", "route_id": "note_detail_ops.get_note", "rule": "id int>0 else 400 {error}"},
    {"action": "get_note", "route_id": "note_detail_ops.get_note", "rule": "missing note 404 {error}"},
    {"action": "get_note", "route_id": "note_detail_ops.get_note", "rule": "GET success 200 note with tags array and pinned bool"},
    {"action": "get_note", "route_id": "note_detail_ops.get_note", "auth": "passcode"},
    {"action": "delete_note", "route_id": "note_detail_ops.delete_note", "fn": "validate_note_id"},
    {"action": "delete_note", "route_id": "note_detail_ops.delete_note", "rule": "id int>0 else 400 {error}"},
    {"action": "delete_note", "route_id": "note_detail_ops.delete_note", "rule": "missing note 404 {error}"},
    {"action": "delete_note", "route_id": "note_detail_ops.delete_note", "rule": "DELETE success 200 {deleted:true,id}"},
    {"action": "delete_note", "route_id": "note_detail_ops.delete_note", "auth": "passcode"},
]
