// Auto-generated deterministic TitanKron bridge for page 'vault' from Plan 0 locked routes.json.
// Do not edit manually — put optional client firewall validators in safety.js.
(function () {
  "use strict";
  tk.registerEndpoint("create_collection", "/api/collections", {"color": "string?", "name": "string"}, "collections_create", {"method": "POST"});
  tk.registerEndpoint("create_snippet", "/api/snippets", {"code": "string", "collection_id": "string?", "language": "string", "notes": "string?", "pinned": "bool?", "tags": "list?", "title": "string"}, "snippets_create", {"method": "POST"});
  tk.registerEndpoint("delete_collection", "/api/collections/{id}", {"id": "string", "user_id": "string?"}, "collections_delete", {"method": "DELETE"});
  tk.registerEndpoint("delete_snippet", "/api/snippets/{id}", {"id": "string", "user_id": "string?"}, "snippets_delete", {"method": "DELETE"});
  tk.registerEndpoint("get_me", "/api/auth/me", {}, "auth_me", {"method": "GET"});
  tk.registerEndpoint("get_snippet", "/api/snippets/{id}", {"id": "string", "user_id": "string?"}, "snippets_get", {"method": "GET"});
  tk.registerEndpoint("list_collections", "/api/collections", {}, "collections_list", {"method": "GET"});
  tk.registerEndpoint("list_snippets", "/api/snippets", {"collection_id": "string?", "language": "string?", "pinned": "bool?", "search": "string?", "tag": "string?"}, "snippets_list", {"method": "GET"});
  tk.registerEndpoint("logout", "/api/auth/logout", {}, "auth_logout", {"method": "POST"});
  tk.registerEndpoint("update_snippet", "/api/snippets/{id}", {"code": "string?", "collection_id": "string?", "id": "string", "language": "string?", "notes": "string?", "pinned": "bool?", "tags": "list?", "title": "string?", "toggle_pinned": "bool?", "user_id": "string?"}, "snippets_update", {"method": "PATCH"});
  tk.registerRoute("vault", "auth");
})();
