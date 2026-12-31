def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def handle(inputs, transport):
    action = transport.get("action")
    user_id = inputs.get("user_id")
    if not user_id:
        return _err(401, "unauthorized")
    snippet_id = inputs.get("id")
    if not snippet_id:
        return _err(404, "snippet not found")

    if action == "get_snippet":
        res = transport["call_db"]("snippets", "get", {"id": snippet_id, "user_id": user_id})
        snippet = res.get("snippet") if isinstance(res, dict) else None
        if not snippet:
            return _err(404, "snippet not found")
        return {"snippet": snippet}

    if action == "update_snippet":
        payload = {"id": snippet_id, "user_id": user_id}
        fields = ["code", "collection_id", "language", "notes", "pinned", "tags", "title"]
        for f in fields:
            if f in inputs and inputs[f] is not None:
                payload[f] = inputs[f]
        if inputs.get("toggle_pinned"):
            res = transport["call_db"]("snippets", "get", {"id": snippet_id, "user_id": user_id})
            current = res.get("snippet") if isinstance(res, dict) else None
            if not current:
                return _err(404, "snippet not found")
            payload["pinned"] = not current.get("pinned", False)
        res = transport["call_db"]("snippets", "update", payload)
        snippet = res.get("snippet") if isinstance(res, dict) else None
        if not snippet:
            return _err(404, "snippet not found")
        return {"snippet": snippet}

    return _err(400, "unknown action")
