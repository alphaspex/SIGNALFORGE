// Auto-generated deterministic TitanKron bridge for page 'board' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("create_comment", "/api/issues/{issue_id}/comments", {"body": "string", "issue_id": "int"}, "comments_create", {"method": "POST"});
  tk.registerEndpoint("create_issue", "/api/issues", {"assignee": "string?", "assignee_user_id": "int?", "created_by": "int?", "description": "string?", "priority": "string?", "project_id": "int", "status": "string?", "title": "string"}, "issues_create", {"method": "POST"});
  tk.registerEndpoint("create_project", "/api/projects", {"description": "string?", "key": "string", "name": "string"}, "projects_create", {"method": "POST"});
  tk.registerEndpoint("delete_issue", "/api/issues/{id}", {"id": "int"}, "issues_delete", {"method": "DELETE"});
  tk.registerEndpoint("delete_project", "/api/projects/{id}", {"id": "int", "mode": "string?"}, "projects_delete", {"method": "DELETE"});
  tk.registerEndpoint("get_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerEndpoint("list_comments", "/api/issues/{issue_id}/comments", {"issue_id": "int"}, "comments_list", {"method": "GET"});
  tk.registerEndpoint("list_issues", "/api/issues", {"assignee_user_id": "int?", "priority": "string?", "project_id": "int?", "search": "string?", "status": "string?"}, "issues_list", {"method": "GET"});
  tk.registerEndpoint("list_projects", "/api/projects", {"archived": "bool?", "include_archived": "string?", "search": "string?"}, "projects_list", {"method": "GET"});
  tk.registerEndpoint("logout", "/api/auth/logout", {}, "auth_logout", {"method": "POST"});
  tk.registerEndpoint("update_issue", "/api/issues/{id}", {"assignee": "string?", "assignee_user_id": "int?", "description": "string?", "id": "int", "priority": "string?", "status": "string?", "title": "string?"}, "issues_update", {"method": "PATCH"});
  tk.registerEndpoint("update_project", "/api/projects/{id}", {"description": "string?", "id": "int", "key": "string?", "name": "string?"}, "projects_update", {"method": "PATCH"});
  tk.registerRoute("board", "auth");
  tk.registerRoute("board", "analytics");
})();
