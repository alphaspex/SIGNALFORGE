FEEDS = 'operations/note_list_ops'

ROUTES = [
    {
        "route_id": "note_list_ops.list_notes",
        "method": "GET",
        "path": "/api/notes",
        "action": "list_notes",
        "auth": "passcode",
        "inputs": {
            "q": "string?",
            "tag": "string?",
            "pinned": "string?",
            "page": "int?",
            "page_size": "int?",
        },
    },
]

OUTBOUND_BRIDGES = ["db/notes"]

ALLOWED_CALLERS = ["frontend"]

RULES = {
    "list_notes": {
        "auth": "passcode",
        "allowed_callers": ["frontend"],
        "outbound_bridges": [{"target": "db/notes", "actions": ["list_notes", "count_notes"]}],
        "inputs": {
            "q": "string?",
            "tag": "string?",
            "pinned": "string?",
            "page": "int?",
            "page_size": "int?",
        },
        "validation": "page>=1 default 1 else 400; page_size>=1 default 50 else 400; pinned true/false only converted to pinned_int 1/0 by logic; never pass created_at to db/notes list_notes/count_notes/search_notes/list_all; db/notes.list_notes args only {page,page_size,pinned_int?,q?,tag?}; db/notes.count_notes only with {} if needed",
    },
}
