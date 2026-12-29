// Auto-generated deterministic TitanKron bridge for page 'set-profile' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("get_profile", "/api/profile", {"user_id": "int"}, "profile_get", {"method": "GET"});
  tk.registerEndpoint("save_profile", "/api/profile", {"age": "int?", "first_name": "string?", "last_name": "string?", "nickname": "string?", "user_id": "int"}, "profile_save", {"method": "POST"});
  tk.registerRoute("page_load", "get_profile");
  tk.registerRoute("save_submit", "save_profile");
})();
