// Auto-generated deterministic TitanKron bridge for page 'analytics' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("activity_list", "/api/activity", {"issue_id": "string?", "limit": "int?", "offset": "int?", "project_id": "string?"}, "activity_list", {"method": "GET"});
  tk.registerEndpoint("auth_logout", "/api/auth/logout", {}, "auth_logout", {"method": "POST"});
  tk.registerEndpoint("auth_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerEndpoint("dashboard_summary", "/api/dashboard/summary", {}, "dashboard_summary", {"method": "GET"});
  tk.registerRoute("analytics", "auth");
  tk.registerRoute("analytics", "board");
})();
