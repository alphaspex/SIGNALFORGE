// Shared bridge: session check wiring only. health_check (GET /health, route_id health_check) wired alongside auth_me.
(function () {
  if (typeof tk === 'undefined' || !tk.registerEndpoint) return;
  tk.registerEndpoint('auth_me', '/api/me', { Authorization: 'string' }, 'auth_me', { method: 'GET' });
  tk.registerEndpoint('health_check', '/health', {}, 'health_check', { method: 'GET' });
  async function healthCheck() {
    var apiBaseUrl = (tk.getState && tk.getState('apiBaseUrl')) || '';
    var base = String(apiBaseUrl).replace(/\/+$/, '');
    var res = await fetch(base + '/health', { method: 'GET' });
    return res.json();
  }
  tk.health_check = healthCheck;
})();
