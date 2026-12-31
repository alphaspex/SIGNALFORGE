def handle(inputs, transport):
    action = transport.get("action")
    if action != "get_summary":
        return {"_response": {"status": 404, "body": {"error": "unknown action"}, "headers": {}, "cookies": []}}

    def call(table, act, payload):
        try:
            return transport["call_db"](table, act, payload) or {}
        except Exception:
            return {}

    issues_res = call("issues", "list_issues", {"assignee_id?": None, "creator_id?": None, "priority?": None, "project_id?": None, "search?": None, "status?": None})
    issues = issues_res.get("issues") or []
    projects_res = call("projects", "list_projects", {})
    projects = projects_res.get("projects") or []
    activity_res = call("activity_log", "list_activity", {"limit": 20})
    recent = activity_res.get("activities") or activity_res.get("activity") or []

    by_status = {"todo": 0, "in_progress": 0, "done": 0, "cancelled": 0}
    by_priority = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    per_project = {}

    for issue in issues:
        if not isinstance(issue, dict):
            continue
        status = issue.get("status") or "todo"
        priority = issue.get("priority") or "medium"
        by_status[status] = by_status.get(status, 0) + 1
        by_priority[priority] = by_priority.get(priority, 0) + 1
        pid = issue.get("project_id")
        if pid:
            bucket = per_project.setdefault(pid, {"total": 0, "done": 0})
            bucket["total"] += 1
            if status == "done":
                bucket["done"] += 1

    project_list = []
    for p in projects:
        if not isinstance(p, dict):
            continue
        pid = p.get("id")
        bucket = per_project.get(pid, {"total": 0, "done": 0})
        total = bucket["total"]
        done = bucket["done"]
        pct = round((done / total * 100) if total else 0, 2)
        # int if whole number for cleaner output
        if pct == int(pct):
            pct = int(pct)
        item = dict(p)
        item["total_issues"] = total
        item["done_issues"] = done
        item["completion_percent"] = pct
        item["completion_percentage"] = pct
        item["percent_complete"] = pct
        project_list.append(item)

    # Ensure newest first if created_at present
    try:
        recent = sorted(recent, key=lambda x: x.get("created_at", "") if isinstance(x, dict) else "", reverse=True)
    except Exception:
        pass
    recent = recent[:20]

    return {
        "total_issues": len(issues),
        "by_status": by_status,
        "by_priority": by_priority,
        "projects": project_list,
        "recent_activity": recent,
    }
