// Auto-generated deterministic TitanKron bridge for page 'set-profile' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("getProfile", "/api/profile", {"user_id": "int"}, "profile_get", {"method": "GET"});
  tk.registerEndpoint("updateProfile", "/api/profile", {"age": "int", "first_name": "string", "last_name": "string", "nickname": "string", "user_id": "int"}, "profile_update", {"method": "POST"});
  tk.registerRoute("set-profile", "home");
  tk.registerRoute("set-profile", "login-register");
})();
