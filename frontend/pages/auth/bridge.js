// Auto-generated deterministic TitanKron bridge for page 'auth' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("check_session", "/api/auth/me", {}, "auth_current_user_me", {"method": "GET"});
  tk.registerEndpoint("login", "/api/auth/login", {"email": "string", "password": "string"}, "auth_login_logout_login", {"method": "POST"});
  tk.registerEndpoint("signup", "/api/auth/signup", {"display_name": "string?", "email": "string", "password": "string"}, "auth_signup_signup", {"method": "POST"});
  tk.registerRoute("auth", "board");
})();
