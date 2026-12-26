"""Operations bridge for room_lifecycle.

HTTP entry only (ALLOWED_CALLERS=[]). Delegates to sibling logic.handle
with inputs['action'] set to the matched route_id.
"""
import importlib.util
import json
import re

try:
    from .logic import handle as _logic_handle
except Exception:
    _logic_handle = None

_logic_module = None


def _load_logic_handle():
    global _logic_handle, _logic_module
    if callable(_logic_handle):
        return _logic_handle
    try:
        spec = importlib.util.spec_from_file_location(
            "room_lifecycle_logic", __file__.rsplit("/", 1)[0] + "/logic.py" if "/" in __file__ else "logic.py"
        )
        if spec is not None and spec.loader is not None:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            _logic_module = module
            _logic_handle = getattr(module, "handle", None)
            return _logic_handle
    except Exception:
        pass
    return None


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_nonempty_string(value):
    return isinstance(value, str) and value.strip() != ""


def _check_optional_token_fields(inputs):
    session_token = inputs.get("session_token")
    if session_token is not None and not isinstance(session_token, str):
        return "session_token must be a string"
    headers = inputs.get("headers")
    if headers is not None and not isinstance(headers, dict):
        return "headers must be a dict"
    header_token = inputs.get("X-Session-Token")
    if header_token is not None and not isinstance(header_token, str):
        return "X-Session-Token must be a string"
    return ""


def validate_health(inputs, transport):
    error = _check_optional_token_fields(inputs)
    if error:
        return (False, error)
    return (True, "")


def validate_create_room(inputs, transport):
    if not _is_nonempty_string(inputs.get("title")):
        return (False, "title is required")
    if not _is_nonempty_string(inputs.get("display_name")):
        return (False, "display_name is required")
    for field in ("ttl_seconds", "capacity", "point_budget", "min_increment"):
        value = inputs.get(field)
        if value is not None and (not _is_int(value) or value <= 0):
            return (False, field + " must be a positive integer")
    error = _check_optional_token_fields(inputs)
    if error:
        return (False, error)
    return (True, "")


def validate_join_room(inputs, transport):
    if not _is_nonempty_string(inputs.get("join_code")):
        return (False, "join_code is required")
    if not _is_nonempty_string(inputs.get("display_name")):
        return (False, "display_name is required")
    requested_role = inputs.get("requested_role")
    if requested_role is not None and not _is_nonempty_string(requested_role):
        return (False, "requested_role must be a string")
    error = _check_optional_token_fields(inputs)
    if error:
        return (False, error)
    return (True, "")


def validate_get_room_state(inputs, transport):
    if not _is_nonempty_string(inputs.get("room_id")):
        return (False, "room_id is required")
    error = _check_optional_token_fields(inputs)
    if error:
        return (False, error)
    return (True, "")


def validate_change_phase(inputs, transport):
    if not _is_nonempty_string(inputs.get("room_id")):
        return (False, "room_id is required")
    phase_action = inputs.get("phase_action") or inputs.get("body_action") or inputs.get("requested_action")
    if not phase_action:
        raw_action = inputs.get("action")
        if _is_nonempty_string(raw_action) and raw_action != "change_phase":
            phase_action = raw_action
    if not _is_nonempty_string(phase_action):
        return (False, "phase_action is required")
    error = _check_optional_token_fields(inputs)
    if error:
        return (False, error)
    return (True, "")


def validate_close_room(inputs, transport):
    if not _is_nonempty_string(inputs.get("room_id")):
        return (False, "room_id is required")
    error = _check_optional_token_fields(inputs)
    if error:
        return (False, error)
    return (True, "")


ROUTES = [
    {
        "route_id": "health",
        "method": "GET",
        "path": "/health",
        "action": "health",
        "auth": "public",
        "inputs": {},
        "rate_limit": None,
        "rules": [{"fn": "validate_health"}],
    },
    {
        "route_id": "create_room",
        "method": "POST",
        "path": "/api/rooms",
        "action": "create_room",
        "auth": "public",
        "inputs": {
            "title": "string",
            "display_name": "string",
            "ttl_seconds": "int?",
            "capacity": "int?",
            "point_budget": "int?",
            "min_increment": "int?",
        },
        "rate_limit": None,
        "rules": [{"fn": "validate_create_room"}],
    },
    {
        "route_id": "join_room",
        "method": "POST",
        "path": "/api/rooms/join",
        "action": "join_room",
        "auth": "public",
        "inputs": {
            "join_code": "string",
            "display_name": "string",
            "requested_role": "string?",
        },
        "rate_limit": "10/min/IP",
        "rules": [{"fn": "validate_join_room"}],
    },
    {
        "route_id": "get_room_state",
        "method": "GET",
        "path": "/api/rooms/:room_id/state",
        "action": "get_room_state",
        "auth": "required",
        "inputs": {
            "room_id": "string",
            "session_token": "string?",
            "headers": "dict?",
            "X-Session-Token": "string?",
        },
        "rate_limit": None,
        "rules": [{"fn": "validate_get_room_state"}],
    },
    {
        "route_id": "change_phase",
        "method": "POST",
        "path": "/api/rooms/:room_id/phase",
        "action": "change_phase",
        "auth": "required",
        "inputs": {
            "room_id": "string",
            "phase_action": "string",
            "action": "string?",
            "session_token": "string?",
            "headers": "dict?",
            "X-Session-Token": "string?",
        },
        "rate_limit": None,
        "rules": [{"fn": "validate_change_phase"}],
    },
    {
        "route_id": "close_room",
        "method": "POST",
        "path": "/api/rooms/:room_id/close",
        "action": "close_room",
        "auth": "required",
        "inputs": {
            "room_id": "string",
            "session_token": "string?",
            "headers": "dict?",
            "X-Session-Token": "string?",
        },
        "rate_limit": None,
        "rules": [{"fn": "validate_close_room"}],
    },
]

OUTBOUND_BRIDGES = [
    "db/audit_events",
    "db/bids",
    "db/finalizations",
    "db/items",
    "db/participants",
    "db/rooms",
    "db/votes",
]

ALLOWED_CALLERS = []

# Token precedence: session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token (merged body/top-level, strip) takes precedence, then top-level X-Session-Token (strip), then headers dict
RULES = [
    {"action": "health", "route_id": "health", "fn": "validate_health", "auth": "public"},
    {"action": "create_room", "route_id": "create_room", "fn": "validate_create_room", "auth": "public"},
    {"action": "join_room", "route_id": "join_room", "fn": "validate_join_room", "auth": "public", "rate_limit": "10/min/IP"},
    {"action": "get_room_state", "route_id": "get_room_state", "fn": "validate_get_room_state", "auth": "required"},
    {"action": "change_phase", "route_id": "change_phase", "fn": "validate_change_phase", "auth": "required"},
    {"action": "close_room", "route_id": "close_room", "fn": "validate_close_room", "auth": "required"},
]

# Dual-acceptance: session_token > X-Session-Token > headers dict (case-insensitive x-session-token). session_token (merged body/top-level, strip) takes precedence, then top-level X-Session-Token (strip), then headers dict. headers/session_token/X-Session-Token are optional in every contract below; auth mode per route is unchanged (public routes do not require a token).
# Dual-acceptance: session_token > X-Session-Token > headers dict (case-insensitive x-session-token). session_token (merged body/top-level, strip) takes precedence, then top-level X-Session-Token (strip), then headers dict. headers/session_token/X-Session-Token are optional in every contract below; auth mode per route is unchanged (public routes do not require a token).
ACTION_CONTRACTS = {
    "health": {"route_id": "health", "action": "health", "auth": "public", "inputs": {"headers": "dict?", "session_token": "string?", "X-Session-Token": "string?"}, "note": "session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token takes precedence, then top-level X-Session-Token, then headers dict"},
    "create_room": {"route_id": "create_room", "action": "create_room", "auth": "public", "inputs": {"title": "string", "display_name": "string", "ttl_seconds": "int?", "capacity": "int?", "point_budget": "int?", "min_increment": "int?", "headers": "dict?", "session_token": "string?", "X-Session-Token": "string?"}, "note": "session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token takes precedence, then top-level X-Session-Token, then headers dict; Outbound db/rooms:create_room translation: HTTP capacity->'capacity?' etc. with defaults forwarded by logic; transport call_db('db/rooms','create_room') payload keys {\"title\":\"string\", \"capacity?\":\"int\", \"min_increment?\":\"int\", \"point_budget?\":\"int\", \"ttl_seconds?\":\"int\"} - always all five keys supplied by logic.py"},
    "join_room": {"route_id": "join_room", "action": "join_room", "auth": "public", "inputs": {"join_code": "string", "display_name": "string", "requested_role": "string?", "headers": "dict?", "session_token": "string?", "X-Session-Token": "string?"}, "rate_limit": "10/min/IP", "note": "session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token takes precedence, then top-level X-Session-Token, then headers dict"},
    "get_room_state": {"route_id": "get_room_state", "action": "get_room_state", "auth": "required", "inputs": {"room_id": "string", "session_token": "string?", "headers": "dict?", "X-Session-Token": "string?"}, "note": "session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token takes precedence, then top-level X-Session-Token, then headers dict"},
    "change_phase": {"route_id": "change_phase", "action": "change_phase", "auth": "required", "inputs": {"room_id": "string", "phase_action": "string", "action": "string?", "session_token": "string?", "headers": "dict?", "X-Session-Token": "string?"}, "note": "session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token takes precedence, then top-level X-Session-Token, then headers dict"},
    "close_room": {"route_id": "close_room", "action": "close_room", "auth": "required", "inputs": {"room_id": "string", "session_token": "string?", "headers": "dict?", "X-Session-Token": "string?"}, "note": "session_token > X-Session-Token > headers dict (case-insensitive x-session-token); session_token takes precedence, then top-level X-Session-Token, then headers dict"},
}

# Outbound db contracts (declaration/documentation only; handle() routing/normalization unchanged).
# db/rooms:create_room via transport call_db('db/rooms','create_room') always receives all five keys supplied by logic.py.
# db/participants:get_by_session outputs flat+participant (participant dict? plus id?/room_id?/role?/session_token?/display_name?/created_at?/error?/code?)
OUTBOUND_ACTION_CONTRACTS = {
    "db/rooms:create_room": {"title": "string", "capacity?": "int", "min_increment?": "int", "point_budget?": "int", "ttl_seconds?": "int"},
    "db/rooms:get_room_by_join_code": {"join_code": "string"},
    "db/participants:get_by_session": {"session_token": "string"},
    "db/participants:create_participant": {"display_name": "string", "role": "string", "room_id": "string", "session_token": "string"},
    "db/participants:create_participant_checked": {"display_name": "string", "role": "string", "room_id": "string", "session_token": "string"},
    "db/audit_events:append_event": {"room_id": "string", "event_type": "string", "actor_display_name": "string", "actor_participant_id": "string?", "created_at": "string", "details": "dict"},
    "db/audit_events:append_events_batch": {"events": "list"},
}

_DEFAULT_STATUS = {
    "health": 200,
    "create_room": 201,
    "join_room": 201,
    "get_room_state": 200,
    "change_phase": 200,
    "close_room": 200,
}


def _header_value(headers, name):
    if not isinstance(headers, dict):
        return None
    wanted = name.lower()
    for key, value in headers.items():
        if isinstance(key, str) and key.lower() == wanted:
            return value
    return None


def _match_route(method, path):
    if not path:
        return (None, {})
    for route in ROUTES:
        if method and route["method"].upper() != str(method).upper():
            continue
        pattern = re.sub(r":([A-Za-z_][A-Za-z0-9_]*)", r"(?P<\1>[^/]+)", route["path"])
        match = re.fullmatch(pattern, path)
        if match:
            return (route, match.groupdict())
    return (None, {})


def _client_ip(inputs, headers, transport):
    for key in ("client_ip", "remote_addr"):
        if inputs.get(key):
            return inputs.get(key)
    forwarded = _header_value(headers, "X-Forwarded-For")
    if forwarded:
        return str(forwarded).split(",")[0].strip()
    if isinstance(transport, dict):
        for key in ("client_ip", "remote_addr", "REMOTE_ADDR"):
            if transport.get(key):
                return transport.get(key)
        environ = transport.get("environ")
        if isinstance(environ, dict) and environ.get("REMOTE_ADDR"):
            return environ.get("REMOTE_ADDR")
    if transport is not None:
        for attr in ("client_ip", "remote_addr"):
            value = getattr(transport, attr, None)
            if value:
                return value
        environ = getattr(transport, "environ", None)
        if isinstance(environ, dict) and environ.get("REMOTE_ADDR"):
            return environ.get("REMOTE_ADDR")
    return None


def _normalize_result(result, route_id):
    default_status = _DEFAULT_STATUS.get(route_id, 200)
    if isinstance(result, tuple) and len(result) == 2:
        first, second = result
        if _is_int(first) and isinstance(second, dict):
            payload = dict(second)
            payload.setdefault("status_code", first)
            return payload
        if isinstance(first, dict) and _is_int(second):
            payload = dict(first)
            payload.setdefault("status_code", second)
            return payload
        if isinstance(first, dict):
            return _normalize_result(first, route_id)
    if not isinstance(result, dict):
        return {"status_code": default_status, "result": result}
    payload = dict(result)
    status_value = payload.get("status_code")
    if not _is_int(status_value):
        status_value = payload.get("code")
    if not _is_int(status_value) and _is_int(payload.get("status")):
        status_value = payload.get("status")
    if payload.get("error"):
        if not _is_int(status_value):
            status_value = 400
        payload["status_code"] = status_value
        if not payload.get("message"):
            payload["message"] = str(payload.get("error"))
        return payload
    if not _is_int(status_value):
        status_value = default_status
    payload["status_code"] = status_value
    return payload


def handle(inputs, transport=None):
    if not isinstance(inputs, dict):
        inputs = {}
    merged = dict(inputs)
    headers = merged.get("headers") if isinstance(merged.get("headers"), dict) else {}
    if not headers and isinstance(transport, dict) and isinstance(transport.get("headers"), dict):
        headers = transport.get("headers")
    body = {}
    raw_body = merged.get("body")
    if isinstance(raw_body, dict):
        body = dict(raw_body)
    elif isinstance(raw_body, str) and raw_body.strip():
        try:
            parsed = json.loads(raw_body)
            if isinstance(parsed, dict):
                body = parsed
        except Exception:
            body = {}
    if isinstance(merged.get("json"), dict):
        body.update(merged.get("json"))
    path = merged.get("path") or merged.get("url") or merged.get("route_path")
    method = merged.get("method")
    route = None
    path_params = {}
    if isinstance(merged.get("path_params"), dict):
        path_params.update(merged.get("path_params"))
    if isinstance(merged.get("params"), dict):
        path_params.update(merged.get("params"))
    matched_route, matched_params = _match_route(method, path if isinstance(path, str) else None)
    if matched_route is not None:
        route = matched_route
        path_params.update(matched_params)
    route_id = merged.get("route_id")
    if not _is_nonempty_string(route_id) and route is not None:
        route_id = route["route_id"]
    if not _is_nonempty_string(route_id):
        candidate = merged.get("action")
        if candidate in _DEFAULT_STATUS:
            route_id = candidate
    if not _is_nonempty_string(route_id):
        route_id = "health"
    original_body_action = body.get("action")
    for key, value in body.items():
        if key == "action" and route_id == "change_phase":
            continue
        merged[key] = value
    for key, value in path_params.items():
        merged[key] = value
    if route_id == "change_phase":
        phase_action = (
            original_body_action
            if _is_nonempty_string(original_body_action) and original_body_action != "change_phase"
            else (merged.get("phase_action") or merged.get("body_action") or merged.get("requested_action"))
        )
        if _is_nonempty_string(phase_action):
            merged["phase_action"] = phase_action
            merged["body_action"] = phase_action
            merged["requested_action"] = phase_action
    # Token precedence: session_token > X-Session-Token > headers dict (case-insensitive x-session-token)
    session_token = merged.get("session_token")
    if isinstance(session_token, str):
        session_token = session_token.strip()
    if not session_token:
        session_token = merged.get("X-Session-Token")
        if isinstance(session_token, str):
            session_token = session_token.strip()
    if not session_token and isinstance(headers, dict):
        session_token = _header_value(headers, "X-Session-Token")
        if isinstance(session_token, str):
            session_token = session_token.strip()
    if session_token:
        merged["session_token"] = session_token
    if headers:
        merged["headers"] = headers
    client_ip = _client_ip(merged, headers, transport)
    if client_ip:
        merged["client_ip"] = client_ip
        merged.setdefault("remote_addr", client_ip)
    merged["action"] = route_id
    merged["route_id"] = route_id
    logic_handle = _load_logic_handle()
    if logic_handle is None and isinstance(transport, dict):
        for key in ("logic_handle", "logic", "handle"):
            if callable(transport.get(key)):
                logic_handle = transport.get(key)
                break
    if logic_handle is None:
        return {"status_code": 500, "error": "logic_unavailable", "message": "logic_unavailable"}
    try:
        result = logic_handle(merged, transport)
    except TypeError:
        result = logic_handle(merged)
    return _normalize_result(result, route_id)


feeds = {"operations/room_lifecycle": handle}
FEEDS = feeds
