def handle(inputs, transport):
    if transport.get("action") != "get_dashboard_summary":
        return {"_response": {"status": 404, "body": {"error": "unknown action"}}}
    # Require auth: accept user injected by engine or sid cookie / Authorization header
    user = transport.get("user") or transport.get("user_id") or transport.get("auth_user") or (inputs or {}).get("user_id")
    cookies = transport.get("cookies") or {}
    headers = transport.get("headers") or {}
    has_auth = bool(user or cookies.get("sid") or cookies.get("session") or cookies.get("token") or headers.get("authorization") or headers.get("cookie"))
    if not has_auth:
        return {"_response": {"status": 401, "body": {"error": "unauthorized"}}}

    projects_res = transport["call_db"]("projects", "list", {}) or {}
    projects = projects_res.get("projects") or []
    issues_res = transport["call_db"]("issues", "issues_list", {}) or {}
    issues = issues_res.get("issues") or []
    activity_res = transport["call_db"]("activity_log", "list_activity", {"limit": 20}) or {}
    recent_activity = activity_res.get("activities") or activity_res.get("activity") or []

    totals_by_status = {"todo": 0, "in_progress": 0, "done": 0, "cancelled": 0}
    counts_by_priority = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    per_project = {}
    for p in projects:
        pid = p.get("id")
        if pid:
            per_project[pid] = {"total": 0, "done": 0, "project": p}
    for issue in issues:
        status = issue.get("status") or "todo"
        priority = issue.get("priority") or "medium"
        if status in totals_by_status:
            totals_by_status[status] += 1
        if priority in counts_by_priority:
            counts_by_priority[priority] += 1
        pid = issue.get("project_id")
        if pid:
            entry = per_project.setdefault(pid, {"total": 0, "done": 0, "project": {}})
            entry["total"] += 1
            if status == "done":
                entry["done"] += 1

    completion = []
    seen = set()
    for p in projects:
        pid = p.get("id")
        seen.add(pid)
        entry = per_project.get(pid, {"total": 0, "done": 0})
        total, done = entry["total"], entry["done"]
        pct = round(done / total * 100 if total else 0, 2)
        completion.append({"project_id": pid, "id": pid, "name": p.get("name"), "project_name": p.get("name"), "key": p.get("key"), "total": total, "done": done, "completion_percentage": pct, "percentage": pct})
    for pid, entry in per_project.items():
        if pid not in seen:
            total, done = entry["total"], entry["done"]
            pct = round(done / total * 100 if total else 0, 2)
            proj = entry.get("project") or {}
            completion.append({"project_id": pid, "id": pid, "name": proj.get("name"), "project_name": proj.get("name"), "key": proj.get("key"), "total": total, "done": done, "completion_percentage": pct, "percentage": pct})

    return {
        "total_projects": projects_res.get("count") if isinstance(projects_res.get("count"), int) else len(projects),
        "total_issues": issues_res.get("count") if isinstance(issues_res.get("count"), int) else len(issues),
        "totals_by_status": totals_by_status,
        "counts_by_priority": counts_by_priority,
        "completion_percentage_per_project": completion,
        "recent_activity": recent_activity,
    }
