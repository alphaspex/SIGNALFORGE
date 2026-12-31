def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def handle(inputs, transport):
    inputs = inputs or {}
    params = transport.get("params") or {}
    snippet_id = inputs.get("id") or params.get("id")
    user_id = inputs.get("user_id")
    if not user_id:
        headers = transport.get("headers") or {}
        user_id = headers.get("x-user-id") or headers.get("x_user_id")
    if not user_id:
        return _err(401, "Unauthorized")
    if not snippet_id:
        return _err(404, "Snippet not found")

    try:
        res = transport["call_db"]("snippets", "get", {"id": snippet_id, "user_id": user_id})
    except Exception:
        return _err(404, "Snippet not found")

    snippet = (res or {}).get("snippet") if isinstance(res, dict) else None
    if not snippet:
        return _err(404, "Snippet not found")
    # Enforce ownership if the returned record carries a user_id.
    owner = snippet.get("user_id") if isinstance(snippet, dict) else None
    if owner and owner != user_id:
        return _err(404, "Snippet not found")

    try:
        transport["call_db"]("snippets", "delete", {"id": snippet_id, "user_id": user_id})
    except Exception:
        return _err(404, "Snippet not found")

    return {"deleted": True, "id": snippet_id}
