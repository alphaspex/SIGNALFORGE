// Auto-generated deterministic TitanKron bridge for page 'board' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("activity_list", "/api/activity", {"issue_id": "string?", "limit": "int?", "offset": "int?", "project_id": "string?"}, "activity_list", {"method": "GET"});
  tk.registerEndpoint("auth_logout", "/api/auth/logout", {}, "auth_logout", {"method": "POST"});
  tk.registerEndpoint("auth_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerEndpoint("comments_create", "/api/issues/{issue_id}/comments", {"body": "string", "issue_id": "string"}, "comments_create", {"method": "POST"});
  tk.registerEndpoint("comments_list", "/api/issues/{issue_id}/comments", {"issue_id": "string"}, "comments_list", {"method": "GET"});
  tk.registerEndpoint("issues_create", "/api/issues", {"assignee_id": "string?", "description": "string?", "priority": "string?", "project_id": "string", "status": "string?", "title": "string"}, "issues_create", {"method": "POST"});
  tk.registerEndpoint("issues_delete", "/api/issues/{id}", {"id": "string"}, "issues_delete", {"method": "DELETE"});
  tk.registerEndpoint("issues_list", "/api/issues", {"assignee_id": "string?", "priority": "string?", "project_id": "string?", "search": "string?", "status": "string?"}, "issues_list", {"method": "GET"});
  tk.registerEndpoint("issues_update", "/api/issues/{id}", {"assignee_id": "string?", "description": "string?", "id": "string", "priority": "string?", "project_id": "string?", "status": "string?", "title": "string?"}, "issues_update", {"method": "PATCH"});
  tk.registerEndpoint("projects_create", "/api/projects", {"description": "string?", "key": "string", "name": "string"}, "projects_create", {"method": "POST"});
  tk.registerEndpoint("projects_delete", "/api/projects/{id}", {"id": "string"}, "projects_delete", {"method": "DELETE"});
  tk.registerEndpoint("projects_list", "/api/projects", {"search": "string?"}, "projects_list", {"method": "GET"});
  tk.registerEndpoint("projects_update", "/api/projects/{id}", {"archived": "bool?", "description": "string?", "id": "string", "key": "string?", "name": "string?"}, "projects_update", {"method": "PATCH"});
  tk.registerRoute("board", "auth");
  tk.registerRoute("board", "analytics");
})();
