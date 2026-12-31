// Auto-generated deterministic TitanKron bridge for page 'analytics' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("analytics_summary", "/api/analytics/summary", {"user_id": "string"}, "analytics_summary", {"method": "GET"});
  tk.registerEndpoint("auth_logout", "/api/auth/logout", {}, "auth_logout", {"method": "POST"});
  tk.registerEndpoint("auth_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerRoute("analytics", "auth");
  tk.registerRoute("analytics", "vault");
  tk.registerRoute("analytics", "analytics");
})();
