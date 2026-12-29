// Auto-generated deterministic TitanKron bridge for page 'home' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("profile_get", "/api/profile", {"user_id": "int"}, "profile_get", {"method": "GET"});
  tk.registerRoute("load_profile", "profile_get");
  tk.registerRoute("home", "auth");
  tk.registerRoute("home", "set-profile");
})();
