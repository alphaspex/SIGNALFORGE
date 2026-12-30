import os

DATABASE_URL = os.environ.get("DATABASE_URL")


def handle(inputs, transport):
    issues_res = transport["call_db"]("issues", "issues_list", {})
    projects_res = transport["call_db"]("projects", "projects_list", {})
    activity_res = transport["call_db"]("issue_activity", "list_activity", {})

    issues = issues_res.get("items", [])
    projects = projects_res.get("projects", [])
    activity_items = activity_res.get("items", [])

    counts_by_priority = {}
    totals_by_status = {}

    for issue in issues:
        priority = issue.get("priority", "unknown")
        status = issue.get("status", "unknown")
        counts_by_priority[priority] = counts_by_priority.get(priority, 0) + 1
        totals_by_status[status] = totals_by_status.get(status, 0) + 1

    project_map = {str(p.get("id")): p.get("name", "Unknown") for p in projects}
    per_project_completion = []

    for project in projects:
        pid = str(project.get("id"))
        project_issues = [i for i in issues if str(i.get("project_id")) == pid]
        total = len(project_issues)
        completed = len([i for i in project_issues if i.get("status") == "done"])
        pct = round((completed / total) * 100, 1) if total > 0 else 0.0
        per_project_completion.append({
            "project_id": pid,
            "project_name": project_map.get(pid, "Unknown"),
            "total_issues": total,
            "completed_issues": completed,
            "completion_percent": pct
        })

    recent_activity = []
    for item in activity_items[:10]:
        recent_activity.append({
            "id": item.get("id"),
            "action": item.get("action"),
            "issue_id": item.get("issue_id"),
            "actor_id": item.get("actor_id"),
            "created_at": item.get("created_at")
        })

    return {
        "counts_by_priority": counts_by_priority,
        "per_project_completion": per_project_completion,
        "recent_activity": recent_activity,
        "totals_by_status": totals_by_status
    }
