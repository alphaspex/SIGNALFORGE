def handle(inputs, transport):
    inputs = inputs or {}
    action = transport.get("action") or inputs.get("action")

    if action == "health_check":
        return {"status": "ok", "storage": "json"}

    if action == "get_analytics_summary":
        # user_id is injected from the verified session by the bridge for
        # auth=required routes; never trust a client-supplied value beyond it.
        user_id = inputs.get("user_id")
        if not user_id:
            return {"_response": {"status": 401, "body": {"error": "unauthorized"}}}

        snippets_res = transport["call_db"]("snippets", "list", {"user_id": user_id})
        snippets = []
        if isinstance(snippets_res, dict):
            snippets = snippets_res.get("snippets") or []
        elif isinstance(snippets_res, list):
            snippets = snippets_res

        collections_res = transport["call_db"]("collections", "list_collections", {"user_id": user_id})
        collections = []
        if isinstance(collections_res, dict):
            collections = collections_res.get("collections") or []
        elif isinstance(collections_res, list):
            collections = collections_res

        by_language = {}
        pinned_count = 0
        for s in snippets:
            if not isinstance(s, dict):
                continue
            lang = s.get("language") or "unknown"
            by_language[lang] = by_language.get(lang, 0) + 1
            if s.get("pinned"):
                pinned_count += 1

        def _ts(s):
            if isinstance(s, dict):
                return str(s.get("updated_at") or s.get("created_at") or "")
            return ""

        recent_activity = sorted(
            [s for s in snippets if isinstance(s, dict)], key=_ts, reverse=True
        )[:10]

        return {
            "by_language": by_language,
            "pinned_count": int(pinned_count),
            "recent_activity": recent_activity,
            "total_collections": int(len(collections)),
            "total_snippets": int(len(snippets)),
        }

    return {"_response": {"status": 404, "body": {"error": "unknown action"}}}
