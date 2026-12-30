// Auto-generated deterministic TitanKron bridge for page 'analytics' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("load_activity", "/api/activity", {"issue_id": "int?", "limit": "int?", "project_id": "int?"}, "activity_list", {"method": "GET"});
  tk.registerEndpoint("load_dashboard", "/api/dashboard/stats", {}, "dashboard_stats", {"method": "GET"});
  tk.registerEndpoint("load_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerEndpoint("logout", "/api/auth/logout", {}, "auth_logout", {"method": "POST"});
  tk.registerRoute("analytics", "board");
  tk.registerRoute("analytics", "auth");
})();
