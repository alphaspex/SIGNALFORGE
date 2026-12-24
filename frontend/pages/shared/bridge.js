// Shared bridge: session check wiring only. health_check (GET /health, route_id health_check) is backend-only and intentionally NOT wired to frontend.
(function () {
  if (typeof tk === 'undefined' || !tk.registerEndpoint) return;
  tk.registerEndpoint('auth_me', '/api/me', { type: 'object', properties: { Authorization: { type: 'string' } } }, 'auth_me', { method: 'GET' });
})();
