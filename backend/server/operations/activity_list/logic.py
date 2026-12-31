def _int(v, default):
    try:
        return int(v)
    except Exception:
        return default


def handle(inputs, transport):
    inputs = inputs or {}
    query = transport.get("query") or {}
    params = transport.get("params") or {}
    merged = {**query, **params, **inputs}

    limit = _int(merged.get("limit"), 50)
    offset = _int(merged.get("offset"), 0)
    limit = max(1, min(limit, 200))
    offset = max(0, offset)

    payload = {"limit": limit, "offset": offset}
    for key in ("issue_id", "project_id"):
        if merged.get(key):
            payload[key] = merged[key]

    result = transport["call_db"]("activity_log", "list_activity", payload)
    activities = result.get("activities") or []
    total = result.get("total", len(activities))

    # Best-effort actor enrichment; never break the contract on failure.
    cache = {}
    for act in activities:
        if not isinstance(act, dict):
            continue
        actor_id = act.get("actor_id")
        if not actor_id:
            continue
        if actor_id not in cache:
            try:
                user = transport["call_db"]("users", "get_user_by_id", {"id": actor_id})
                cache[actor_id] = user if user.get("found") else None
            except Exception:
                cache[actor_id] = None
        user = cache[actor_id]
        if user:
            if user.get("display_name"):
                act["actor_display_name"] = user["display_name"]
            if user.get("email"):
                act["actor_email"] = user["email"]

    return {"activities": activities, "total": int(total)}
