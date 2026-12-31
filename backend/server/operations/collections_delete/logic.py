def _err(status, msg):
    return {"_response": {"status": status, "body": {"error": msg}, "headers": {}, "cookies": []}}


def handle(inputs, transport):
    inputs = inputs or {}
    params = transport.get("params") or {}
    cid = inputs.get("id") or params.get("id")
    user_id = inputs.get("user_id")
    if not user_id:
        return _err(401, "unauthorized")
    if not cid:
        return _err(404, "collection not found")

    try:
        res = transport["call_db"]("collections", "get_collection", {"id": cid, "user_id": user_id})
    except Exception:
        return _err(404, "collection not found")
    collection = (res or {}).get("collection")
    if not collection:
        return _err(404, "collection not found")

    try:
        listed = transport["call_db"]("snippets", "list", {"user_id": user_id, "collection_id": cid})
        for snip in (listed or {}).get("snippets") or []:
            sid = snip.get("id") if isinstance(snip, dict) else None
            if sid:
                transport["call_db"]("snippets", "update", {"id": sid, "user_id": user_id, "collection_id": None})
        deleted = transport["call_db"]("collections", "delete_collection", {"id": cid, "user_id": user_id})
    except Exception as e:
        return _err(500, str(e) or "delete failed")

    return {"deleted": True, "id": (deleted or {}).get("id") or cid}
