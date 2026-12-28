"""Operations bridge for profile capability.

Defines incoming HTTP routes, outbound DB targets, allowed callers,
and rules. Delegates authenticated requests to logic via transport.
"""

import json


ROUTES = [
    {
        "route_id": "profile-me",
        "method": "GET",
        "path": "/api/profile/me",
        "action": "me",
        "auth": "required",
        "inputs": {},
    },
    {
        "route_id": "profile-save",
        "method": "POST",
        "path": "/api/profile/save",
        "action": "save",
        "auth": "required",
        "inputs": {
            "first_name": "string required",
            "last_name": "string required",
            "age": "int|string required (positive int or numeric string)",
            "nickname": "string required",
        },
    },
]


OUTBOUND_BRIDGES = [
    "db/profiles.profiles.get_by_user_id",
    "db/profiles.profiles.upsert_by_user_id",
    "db/users.users.get_by_id",
]


ALLOWED_CALLERS = ["frontend"]


RULES = {
    "ownership_enforced": True,
    "no_admin": True,
    "no_other_routes": True,
    "user_id_from_token_only": True,
}


def _find_route(method, path):
    for route in ROUTES:
        if method and path:
            if route["method"] == method and route["path"] == path:
                return route
        elif path:
            if route["path"] == path:
                return route
    return None


def _find_route_by_action(action):
    for route in ROUTES:
        if route["action"] == action:
            return route
    return None


def _extract_headers(inputs, transport):
    if isinstance(inputs, dict):
        headers = inputs.get("headers")
        if isinstance(headers, dict):
            return headers
    if isinstance(transport, dict):
        headers = transport.get("headers")
        if isinstance(headers, dict):
            return headers
    return {}


def _extract_body(inputs):
    if not isinstance(inputs, dict):
        return {}
    body = inputs.get("body")
    if isinstance(body, dict):
        return dict(body)
    if isinstance(body, str) and body.strip():
        try:
            parsed = json.loads(body)
        except Exception:
            return {}
        if isinstance(parsed, dict):
            return dict(parsed)
        return {}
    # Internal callers may pass fields at top level.
    fields = {}
    for key in ("first_name", "last_name", "age", "nickname"):
        if key in inputs:
            fields[key] = inputs[key]
    return fields


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    if not isinstance(transport, dict):
        transport = {}

    method = inputs.get("method") or transport.get("method")
    path = inputs.get("path") or transport.get("path")
    if isinstance(method, str):
        method = method.upper()
    else:
        method = None
    if not isinstance(path, str):
        path = None

    route = _find_route(method, path)
    if route is None and inputs.get("action"):
        route = _find_route_by_action(inputs.get("action"))
    if route is None:
        return {"status": 404, "body": {"error": "not_found"}}

    action = route["action"]
    headers = _extract_headers(inputs, transport)
    logic_inputs = {"action": action, "headers": headers}

    # Preserve auth header aliases when present at top level.
    for key in ("authorization", "auth_header"):
        if inputs.get(key):
            logic_inputs[key] = inputs[key]
        elif isinstance(headers, dict) and headers.get(key):
            logic_inputs[key] = headers[key]

    if action == "save":
        body = _extract_body(inputs)
        for key, value in body.items():
            logic_inputs[key] = value

    call_service = transport.get("call_service")
    if callable(call_service):
        return call_service("operations/profile", action, logic_inputs)

    return {"status": 500, "body": {"error": "transport_unavailable"}}
