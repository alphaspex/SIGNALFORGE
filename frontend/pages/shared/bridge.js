(function () {
  'use strict';
  /* Testament: String route_id fix - request(routeId, {params, body}) MUST receive a plain string route_id. Previously an endpoint/route object was coerced to '[object Object]' as a map key causing 'Unknown route_id: [object Object]'. Fix: normalizeRouteId() uses strings verbatim, defensively extracts route_id||id||from||to only when that extracted value is a string from a non-null object, never uses the object itself as a key, and throws a clear Error mentioning expected string route_id otherwise. Named helpers call request with STRING LITERALS only, never request(ROUTES.x) or request(endpointObject). Pre-existing window.tkBridge.request is preserved by wrapping/normalizing it the same way. Schema fix: update_todo id:string and delete_todo id:string (required non-empty string, coerced from number if needed, encodeURIComponent in buildUrl). */
  var host = null;
  try { if (typeof tk !== 'undefined' && tk) host = tk; } catch (e) {}
  try { if (!host && typeof window !== 'undefined' && window.tk) host = window.tk; } catch (e) {}
  if (!host) host = {};
  try { if (typeof window !== 'undefined' && !window.tk) window.tk = host; } catch (e) {}
  var prevBridge = null;
  var prevRequest = null;
  try { if (typeof window !== 'undefined' && window.tkBridge && typeof window.tkBridge.request === 'function') { prevBridge = window.tkBridge; prevRequest = window.tkBridge.request; } } catch (e) {}
  try { if (!prevRequest && host && host.bridge && typeof host.bridge.request === 'function') prevRequest = host.bridge.request; } catch (e) {}

  var ROUTES = {
    list_todos: { method: 'GET', url: '/api/todos', route_id: 'list_todos', schema: { todos: 'array' } },
    create_todo: { method: 'POST', url: '/api/todos', route_id: 'create_todo', schema: { title: 'string' } },
    update_todo: { method: 'PATCH', url: '/api/todos/:id', route_id: 'update_todo', schema: { done: 'boolean', id: 'string' } },
    delete_todo: { method: 'DELETE', url: '/api/todos/:id', route_id: 'delete_todo', schema: { id: 'string' } },
    health: { method: 'GET', url: '/health', route_id: 'health', schema: { status: 'string' } }
  };

  function normalizeRouteId(routeId) {
    if (typeof routeId === 'string' && routeId) return routeId;
    if (routeId !== null && typeof routeId === 'object') {
      var cand = routeId.route_id || routeId.id || routeId.from || routeId.to;
      if (typeof cand === 'string' && cand) return cand;
    }
    throw new Error('request(routeId, options): expected string route_id, received ' + (routeId === null ? 'null' : typeof routeId) + ' - pass a plain string route_id such as list_todos');
  }

  function getApiBaseUrl() {
    try { if (host && typeof host.getApiBaseUrl === 'function') return String(host.getApiBaseUrl() || '').replace(/\/+$/, ''); } catch (e) {}
    var base = '';
    try { base = (typeof window !== 'undefined' && (window.TK_API_BASE_URL || window.__API_BASE_URL__ || window.API_BASE_URL)) || ''; } catch (e) {}
    if (!base) { try { base = localStorage.getItem('tk_api_base_url') || ''; } catch (e) {} }
    if (!base) { try { if (host && typeof host.getState === 'function') base = host.getState('api_base_url') || ''; } catch (e) {} }
    return String(base || '').replace(/\/+$/, '');
  }

  function buildUrl(routeIdInput, params) {
    var routeId = normalizeRouteId(routeIdInput);
    var route = ROUTES[routeId];
    if (!route) throw new Error('Unknown route_id: ' + routeId);
    var url = route.url;
    var p = params || {};
    url = url.replace(/:([A-Za-z0-9_]+)/g, function (match, key) {
      var v = p[key];
      if (v === undefined || v === null || v === '') throw new Error('Missing required param: ' + key + ' for route ' + routeId);
      return encodeURIComponent(String(v));
    });
    return url;
  }

  function validate(routeIdInput, params, body) {
    var routeId = normalizeRouteId(routeIdInput);
    var p = params || {};
    var b = body || {};
    if (routeId === 'create_todo') {
      var title = b.title;
      if (typeof title !== 'string' || title.trim().length < 1 || title.trim().length > 100) return { ok: false, error: 'title trimmed length 1-100 required' };
    }
    if (routeId === 'update_todo') {
      var uid = p.id; if (typeof uid === 'number') uid = String(uid);
      if (typeof uid !== 'string' || uid.length < 1) return { ok: false, error: 'id required as non-empty string and done boolean required' };
      if (typeof b.done !== 'boolean') return { ok: false, error: 'done boolean required and id required as non-empty string' };
    }
    if (routeId === 'delete_todo') {
      var did = p.id; if (typeof did === 'number') did = String(did);
      if (typeof did !== 'string' || did.length < 1) return { ok: false, error: 'id required as non-empty string' };
    }
    return { ok: true };
  }

  async function request(routeIdInput, options) {
    var routeId = normalizeRouteId(routeIdInput);
    var route = ROUTES[routeId];
    if (!route) throw new Error('Unknown route_id: ' + routeId);
    var opts = options || {};
    var params = opts.params || {};
    var body = opts.body;
    var check = validate(routeId, params, body);
    if (!check.ok) throw new Error(check.error);
    var url = buildUrl(routeId, params);
    var fetchOpts = { method: route.method };
    if (typeof body !== 'undefined' && body !== null && (route.method === 'POST' || route.method === 'PATCH')) fetchOpts.body = body;
    var apiFetchFn = null;
    try { if (host && typeof host.apiFetch === 'function') apiFetchFn = host.apiFetch; } catch (e) {}
    if (apiFetchFn) {
      var result = await apiFetchFn(url, fetchOpts);
      if (result === undefined || result === null) return null;
      if (typeof result === 'string') { if (!result.trim()) return null; try { return JSON.parse(result); } catch (e) { return result; } }
      if (typeof result === 'object' && typeof result.json === 'function' && typeof result.ok !== 'undefined') {
        if (result.status === 204) return null;
        if (!result.ok) { var em = 'Request failed with status ' + result.status; try { var ed = await result.clone().json(); if (ed && ed.message) em = ed.message; } catch (e) {} var err = new Error(em); err.status = result.status; throw err; }
        try { return await result.json(); } catch (e) { return null; }
      }
      return result;
    }
    if (typeof fetch !== 'function') throw new Error('tk.apiFetch is not available');
    var fullUrl = getApiBaseUrl() + url;
    var fo = { method: route.method, headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' } };
    if (typeof body !== 'undefined' && body !== null && (route.method === 'POST' || route.method === 'PATCH')) fo.body = typeof body === 'string' ? body : JSON.stringify(body);
    var res = await fetch(fullUrl, fo);
    if (res.status === 204) return null;
    if (!res.ok) { var msg = 'Request failed with status ' + res.status; try { var data = await res.json(); if (data && data.message) msg = data.message; else if (data && data.error) msg = data.error; } catch (e) {} var err2 = new Error(msg); err2.status = res.status; throw err2; }
    try { var txt = await res.text(); if (!txt || !txt.trim()) return null; return JSON.parse(txt); } catch (e) { return null; }
  }

  function wrappedRequest(routeIdInput, options) {
    var routeId = normalizeRouteId(routeIdInput);
    if (prevRequest && prevRequest !== request) {
      try { return prevRequest(routeId, options || {}); } catch (e) { if (e && /expected string route_id/.test(String(e.message || ''))) throw e; return request(routeId, options); }
    }
    return request(routeId, options);
  }

  var tkBridge = {
    ROUTES: ROUTES,
    routes: ROUTES,
    buildUrl: buildUrl,
    normalizeRouteId: normalizeRouteId,
    request: wrappedRequest,
    validate: validate,
    getApiBaseUrl: getApiBaseUrl,
    health: function () { return request('health', {}); },
    list_todos: function () { return request('list_todos', {}); },
    create_todo: function (titleOrBody) { var title = typeof titleOrBody === 'string' ? titleOrBody : (titleOrBody && titleOrBody.title); return request('create_todo', { body: { title: title } }); },
    update_todo: function (idOrParams, doneOrBody) { var id = (idOrParams !== null && typeof idOrParams === 'object') ? idOrParams.id : idOrParams; var done = (doneOrBody !== null && typeof doneOrBody === 'object') ? doneOrBody.done : doneOrBody; if (idOrParams && typeof idOrParams === 'object' && doneOrBody === undefined && typeof idOrParams.done !== 'undefined') done = idOrParams.done; return request('update_todo', { params: { id: id }, body: { done: done } }); },
    delete_todo: function (idOrParams) { var id = (idOrParams !== null && typeof idOrParams === 'object') ? idOrParams.id : idOrParams; return request('delete_todo', { params: { id: id } }); }
  };
  if (prevBridge) { try { Object.keys(prevBridge).forEach(function (k) { if (!(k in tkBridge)) tkBridge[k] = prevBridge[k]; }); } catch (e) {} tkBridge.request = wrappedRequest; }

  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('list_todos', '/api/todos', { todos: 'array' }, 'list_todos', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('create_todo', '/api/todos', { title: 'string' }, 'create_todo', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('update_todo', '/api/todos/:id', { done: 'boolean', id: 'string' }, 'update_todo', { method: 'PATCH' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('delete_todo', '/api/todos/:id', { id: 'string' }, 'delete_todo', { method: 'DELETE' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('health', '/health', { status: 'string' }, 'health', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') { tk.registerRoute('list_todos', 'list_todos'); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') { tk.registerRoute('create_todo', 'create_todo'); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') { tk.registerRoute('update_todo', 'update_todo'); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') { tk.registerRoute('delete_todo', 'delete_todo'); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') { tk.registerRoute('health', 'health'); } } catch (e) {}
  try { if (host && typeof host.registerRoute === 'function' && host !== (typeof tk !== 'undefined' ? tk : null)) { host.registerRoute('list_todos', 'list_todos'); host.registerRoute('create_todo', 'create_todo'); host.registerRoute('update_todo', 'update_todo'); host.registerRoute('delete_todo', 'delete_todo'); host.registerRoute('health', 'health'); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerValidator === 'function') { tk.registerValidator(function (payload, signal) { var p = payload || {}; var routeId = signal || p.route_id || p.signal; if (routeId === 'create_todo') return validate('create_todo', p.params || p, p.body || p); if (routeId === 'update_todo') return validate('update_todo', p.params || p, p.body || p); if (routeId === 'delete_todo') return validate('delete_todo', p.params || p, p.body || p); return { ok: true }; }); } } catch (e) {}
  try { if (host && typeof host.registerValidator === 'function' && host !== (typeof tk !== 'undefined' ? tk : null)) { host.registerValidator(function (payload, signal) { var p = payload || {}; var routeId = signal || p.route_id || p.signal; if (routeId === 'create_todo') return validate('create_todo', p.params || p, p.body || p); if (routeId === 'update_todo') return validate('update_todo', p.params || p, p.body || p); if (routeId === 'delete_todo') return validate('delete_todo', p.params || p, p.body || p); return { ok: true }; }); } } catch (e) {}
  try { if (typeof window !== 'undefined') window.tkBridge = tkBridge; } catch (e) {}
  try { host.bridge = tkBridge; } catch (e) {}
  try { if (typeof window !== 'undefined' && window.tk) window.tk.bridge = tkBridge; } catch (e) {}
})();
