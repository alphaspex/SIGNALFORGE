// Auto-generated deterministic TitanKron bridge for page 'login-register' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("auth_login", "/api/auth/login", {"email": "string", "password": "string"}, "auth_login", {"method": "POST"});
  tk.registerEndpoint("auth_register", "/api/auth/register", {"email": "string", "password": "string"}, "auth_register", {"method": "POST"});
  tk.registerRoute("go_set_profile", "set-profile");
  tk.registerRoute("go_home", "home");
})();
