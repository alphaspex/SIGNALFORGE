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
    "db/users.users.get_by_id",
    "db/profiles.profiles.get_by_user_id",
    "db/profiles.profiles.upsert_by_user_id",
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
    headers = {}
    if isinstance(inputs, dict) and isinstance(inputs.get("headers"), dict):
        headers = dict(inputs["headers"])
    elif isinstance(transport, dict) and isinstance(transport.get("headers"), dict):
        headers = dict(transport["headers"])
    elif isinstance(getattr(transport, "headers", None), dict):
        headers = dict(transport.headers)
    for key in list(headers):
        if isinstance(key, str) and key.lower() not in headers:
            headers[key.lower()] = headers[key]
    return headers


def _extract_body(inputs):
    if not isinstance(inputs, dict):
        return {}
    keys = ("first_name", "last_name", "age", "nickname")
    fields = {k: inputs[k] for k in keys if k in inputs}
    body = inputs.get("body")
    parsed = {}
    if isinstance(body, dict):
        parsed = body
    elif isinstance(body, str) and body.strip():
        try:
            parsed = json.loads(body)
        except Exception:
            parsed = {}
    if isinstance(parsed, dict):
        for key in keys:
            if key in parsed:
                fields[key] = parsed[key]
    return fields


def _validate(action, headers, logic_inputs):
    token = (logic_inputs.get("authorization") or logic_inputs.get("auth_header")
             or headers.get("authorization") or headers.get("auth_header"))
    if not token or (isinstance(token, str) and not token.strip()):
        return {"status": 401, "body": {"error": "unauthorized"}}
    if action == "save":
        for key in ("first_name", "last_name", "age", "nickname"):
            value = logic_inputs.get(key)
            if value is None or (isinstance(value, str) and not value.strip()):
                return {"status": 400, "body": {"error": "validation_error"}}
        try:
            age = int(logic_inputs["age"])
        except Exception:
            return {"status": 400, "body": {"error": "validation_error"}}
        if age <= 0:
            return {"status": 400, "body": {"error": "validation_error"}}
        logic_inputs["age"] = age
    return None


def handle(inputs, transport):
    if not isinstance(inputs, dict):
        inputs = {}
    def _tget(key):
        return transport.get(key) if isinstance(transport, dict) else getattr(transport, key, None)
    method = inputs.get("method") or _tget("method")
    path = inputs.get("path") or _tget("path")
    method = method.upper() if isinstance(method, str) else None
    path = path if isinstance(path, str) else None
    route = _find_route(method, path)
    if route is None and inputs.get("action"):
        route = _find_route_by_action(inputs.get("action"))
    if route is None:
        return {"status": 404, "body": {"error": "not_found"}}
    action = route["action"]
    headers = _extract_headers(inputs, transport)
    logic_inputs = {"action": action, "headers": headers}
    for key in ("authorization", "auth_header"):
        value = inputs.get(key) or headers.get(key)
        if value:
            logic_inputs[key] = value
    if action == "save":
        body = _extract_body(inputs)
        for key in ("first_name", "last_name", "age", "nickname"):
            if key in body:
                logic_inputs[key] = body[key]
    error = _validate(action, headers, logic_inputs)
    if error is not None:
        return error
    call_service = _tget("call_service")
    if callable(call_service):
        return call_service("operations/profile", action, logic_inputs)
    return {"status": 500, "body": {"error": "transport_unavailable"}}
