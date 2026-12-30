// Auto-generated deterministic TitanKron bridge for page 'auth' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("auth_login", "/api/auth/login", {"email": "string", "password": "string"}, "auth_login", {"method": "POST"});
  tk.registerEndpoint("auth_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerEndpoint("auth_signup", "/api/auth/signup", {"display_name": "string?", "email": "string", "password": "string"}, "auth_signup", {"method": "POST"});
  tk.registerRoute("auth", "board");
})();
