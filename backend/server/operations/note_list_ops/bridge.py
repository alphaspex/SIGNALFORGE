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
        "outputs": {
            "items": "list",
            "total": "int",
            "page": "int",
            "page_size": "int",
            "pages": "int",
            "status_code": "int",
            "error": "string?",
        },
    },
]

OUTBOUND_BRIDGES = ["db/notes"]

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
            "page_size": "int?",
        },
        "outputs": {
            "items": "list",
            "total": "int",
            "page": "int",
            "page_size": "int",
            "pages": "int",
            "status_code": "int",
            "error": "string?",
        },
        "validation": "page default 1 and page_size default 50 when absent/invalid; pinned bool/int/true/1/false/0 converted to pinned_int 1/0 by logic and omitted when absent; never pass created_at to db/notes; db/notes.list_notes args only {page,page_size,pinned_int?,q?,tag?}; always return items,total,page,page_size,pages,status_code including empty results; downstream error status_code 500 with total 0 pages 0",
    },
}
