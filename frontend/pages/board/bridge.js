// Auto-generated deterministic TitanKron bridge for page 'board' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("createComment", "/api/issues/{issue_id}/comments", {"body": "string", "issue_id": "string"}, "comments_list_create_create", {"method": "POST"});
  tk.registerEndpoint("createIssue", "/api/issues", {"assignee": "string?", "description": "string?", "priority": "string?", "project_id": "string", "status": "string?", "title": "string"}, "issues_list_create_create", {"method": "POST"});
  tk.registerEndpoint("createProject", "/api/projects", {"description": "string?", "key": "string", "name": "string"}, "projects_list_create_create", {"method": "POST"});
  tk.registerEndpoint("deleteIssue", "/api/issues/{id}", {"id": "string"}, "issue_update_delete_delete", {"method": "DELETE"});
  tk.registerEndpoint("deleteProject", "/api/projects/{id}", {"id": "string"}, "project_update_delete_delete", {"method": "DELETE"});
  tk.registerEndpoint("getCurrentUser", "/api/auth/me", {}, "auth_current_user_me", {"method": "GET"});
  tk.registerEndpoint("listComments", "/api/issues/{issue_id}/comments", {"issue_id": "string"}, "comments_list_create_list", {"method": "GET"});
  tk.registerEndpoint("listIssues", "/api/issues", {"priority": "string?", "project_id": "string?", "search": "string?", "status": "string?"}, "issues_list_create_list", {"method": "GET"});
  tk.registerEndpoint("listProjects", "/api/projects", {"include_archived": "bool?"}, "projects_list_create_list", {"method": "GET"});
  tk.registerEndpoint("logout", "/api/auth/logout", {}, "auth_login_logout_logout", {"method": "POST"});
  tk.registerEndpoint("updateIssue", "/api/issues/{id}", {"assignee?": "string", "assignee_id?": "string", "description?": "string", "id": "string", "priority?": "string", "project_id?": "string", "status?": "string", "title?": "string"}, "issue_update_delete_update", {"method": "PATCH"});
  tk.registerEndpoint("updateProject", "/api/projects/{id}", {"archived": "bool?", "description": "string?", "id": "string", "key": "string?", "name": "string?"}, "project_update_delete_update", {"method": "PATCH"});
  tk.registerRoute("board", "auth");
  tk.registerRoute("board", "analytics");
})();
