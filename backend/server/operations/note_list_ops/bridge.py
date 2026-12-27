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
        },
    },
]

OUTBOUND_BRIDGES = [{"target": "db/notes", "actions": ["list_notes"]}]

ALLOWED_CALLERS = ["frontend"]

RULES = {
    "list_notes": {
        "auth": "passcode",
        "allowed_callers": ["frontend"],
        "outbound_bridges": [{"target": "db/notes", "actions": ["list_notes"]}],
        "inputs": {
            "q": "string?",
            "tag": "string?",
            "pinned": "string?",
            "page": "int?",
        },
        "page_size": 50,
        "validation": "page>=1 default 1 else 400; pinned true/false only",
    },
}
