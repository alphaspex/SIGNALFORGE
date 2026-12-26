FEEDS = "operations/moderation_finalization"

ROUTES = [
    {
        "route_id": "lock_voting",
        "method": "POST",
        "path": "/api/rooms/:room_id/moderation/lock-voting",
        "action": "lock_voting",
        "inputs": {"room_id": "string", "session_token": "string?", "headers": "dict?"},
        "auth": "required",
        "rate_limit": None,
    },
    {
        "route_id": "promote_participant",
        "method": "POST",
        "path": "/api/rooms/:room_id/participants/:participant_id/promote",
        "action": "promote_participant",
        "inputs": {"room_id": "string", "participant_id": "string", "session_token": "string?", "headers": "dict?"},
        "auth": "required",
        "rate_limit": None,
    },
    {
        "route_id": "finalize_room",
        "method": "POST",
        "path": "/api/rooms/:room_id/finalize",
        "action": "finalize_room",
        "inputs": {"room_id": "string", "session_token": "string?", "headers": "dict?"},
        "auth": "required",
        "rate_limit": None,
    },
    {
        "route_id": "list_audit",
        "method": "GET",
        "path": "/api/rooms/:room_id/audit",
        "action": "list_audit",
        "inputs": {"room_id": "string", "session_token": "string?", "headers": "dict?"},
        "auth": "required",
        "rate_limit": None,
    },
    {
        "route_id": "export_room",
        "method": "GET",
        "path": "/api/rooms/:room_id/export",
        "action": "export_room",
        "inputs": {"room_id": "string", "session_token": "string?", "headers": "dict?", "format": "string?"},
        "auth": "required",
        "rate_limit": None,
    },
]

OUTBOUND_BRIDGES = {
    "db/rooms": ["get_room", "lazy_expire", "set_voting_locked", "update_phase"],
    "db/participants": ["get_by_session", "get_by_id_in_room", "list_by_room", "promote_to_moderator"],
    "db/items": ["list_by_room", "get_by_id_in_room"],
    "db/bids": ["list_by_room", "get_highest_per_item"],
    "db/votes": ["list_by_room", "counts_by_room"],
    "db/audit_events": ["append_event", "list_by_room"],
    "db/finalizations": ["compute_and_store", "get_by_room"],
}

ALLOWED_CALLERS = []

RULES = [
    {
        "action": "lock_voting",
        "route_id": "lock_voting",
        "auth": "owner_or_moderator",
        "lazy_expire_mutation_block_409": True,
        "phase_must_be": "voting",
        "already_locked_409": True,
        "token_source": "header X-Session-Token (case-insensitive, precedence) or body session_token",
        "session_token_required_in_body": False,
    },
    {
        "action": "promote_participant",
        "route_id": "promote_participant",
        "auth": "owner_only",
        "lazy_expire_mutation_block_409": True,
        "target_must_be_participant": True,
        "token_source": "header X-Session-Token (case-insensitive, precedence) or body session_token",
        "session_token_required_in_body": False,
    },
    {
        "action": "finalize_room",
        "route_id": "finalize_room",
        "auth": "owner_or_moderator",
        "allowed_phases": ["voting", "closed"],
        "lazy_expire_first": True,
        "idempotent": True,
        "token_source": "header X-Session-Token (case-insensitive, precedence) or body session_token",
        "session_token_required_in_body": False,
    },
    {
        "action": "list_audit",
        "route_id": "list_audit",
        "auth": "owner_or_moderator",
        "get_allowed_after_closure_expiry": True,
        "token_source": "header X-Session-Token (case-insensitive, precedence) or body session_token",
        "session_token_required_in_body": False,
    },
    {
        "action": "export_room",
        "route_id": "export_room",
        "auth": "owner_or_moderator",
        "formats": ["json", "text"],
        "default_format": "json",
        "get_allowed_after_closure_expiry": True,
        "token_source": "header X-Session-Token (case-insensitive, precedence) or body session_token",
        "session_token_required_in_body": False,
    },
]


def handle(inputs, transport=None):
    try:
        from . import logic
    except ImportError:
        import logic
    return logic.handle(inputs, transport)
