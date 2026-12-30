def handle(inputs, transport):
    action = transport.get("action") or (inputs or {}).get("action")
    if action and action != "get_dashboard_stats":
        return {"_response": {"status": 404, "body": {"error": "Unknown action"}, "headers": {}, "cookies": []}}
    try:
        issues = (transport["call_db"]("issues", "list_issues", {}) or {}).get("issues") or []
        projects = (transport["call_db"]("projects", "list_projects", {}) or {}).get("projects") or []
        activity_res = transport["call_db"]("activity_log", "list_activity", {"limit": 20}) or {}
    except Exception as exc:
        return {"_response": {"status": 500, "body": {"error": str(exc)}, "headers": {}, "cookies": []}}
    recent_activity = (activity_res.get("activities") or activity_res.get("activity") or [])[:20]
    by_status = {"backlog": 0, "in_progress": 0, "review": 0, "done": 0}
    by_priority = {"low": 0, "medium": 0, "high": 0, "urgent": 0}
    per_project_map = {}
    for p in projects:
        pid = p.get("id")
        entry = dict(p)
        entry.update({"project_id": pid, "id": pid, "total": 0, "done": 0, "completion_percentage": 0.0})
        per_project_map[pid] = entry
    for issue in issues:
        status = issue.get("status") or "backlog"
        if status in by_status:
            by_status[status] += 1
        priority = issue.get("priority") or "medium"
        if priority in by_priority:
            by_priority[priority] += 1
        pid = issue.get("project_id")
        if pid not in per_project_map:
            per_project_map[pid] = {"project_id": pid, "id": pid, "key": issue.get("project_key"), "name": issue.get("project_name"), "total": 0, "done": 0, "completion_percentage": 0.0}
        per_project_map[pid]["total"] += 1
        if status == "done":
            per_project_map[pid]["done"] += 1
    per_project = []
    for entry in per_project_map.values():
        total = entry["total"]
        entry["completion_percentage"] = float(entry["done"] / total * 100) if total else 0.0
        per_project.append(entry)
    total_issues = len(issues)
    completion_percentage = float(by_status["done"] / total_issues * 100) if total_issues else 0.0
    return {"by_priority": by_priority, "by_status": by_status, "completion_percentage": completion_percentage, "per_project": per_project, "recent_activity": recent_activity, "total_issues": int(total_issues)}
