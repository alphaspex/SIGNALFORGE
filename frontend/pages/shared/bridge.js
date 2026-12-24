(function () {
  'use strict';

  var host = null;
  try { if (typeof tk !== 'undefined' && tk) host = tk; } catch (e) {}
  try { if (!host && typeof window !== 'undefined' && window.tk) host = window.tk; } catch (e) {}
  if (!host) host = {};
  try { if (typeof window !== 'undefined' && !window.tk) window.tk = host; } catch (e) {}

  var ROUTES = {
    list_todos: { method: 'GET', url: '/api/todos', route_id: 'list_todos', schema: { todos: 'array' } },
    create_todo: { method: 'POST', url: '/api/todos', route_id: 'create_todo', schema: { title: 'string' } },
    update_todo: { method: 'PATCH', url: '/api/todos/:id', route_id: 'update_todo', schema: { done: 'boolean', id: 'int' } },
    delete_todo: { method: 'DELETE', url: '/api/todos/:id', route_id: 'delete_todo', schema: { id: 'int' } },
    health: { method: 'GET', url: '/health', route_id: 'health', schema: { status: 'string' } }
  };

  function buildUrl(routeId, params) {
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

  function validate(routeId, params, body) {
    var p = params || {};
    var b = body || {};
    if (routeId === 'create_todo') {
      var title = b.title;
      if (typeof title !== 'string' || title.trim().length < 1 || title.trim().length > 100) {
        return { ok: false, error: 'title trimmed length 1-100 required' };
      }
    }
    if (routeId === 'update_todo') {
      if (p.id === undefined || p.id === null || p.id === '') return { ok: false, error: 'id required' };
      if (typeof b.done !== 'boolean') return { ok: false, error: 'done boolean required and id required' };
    }
    if (routeId === 'delete_todo') {
      if (p.id === undefined || p.id === null || p.id === '') return { ok: false, error: 'id required' };
    }
    return { ok: true };
  }

  async function request(routeId, options) {
    var route = ROUTES[routeId];
    if (!route) throw new Error('Unknown route_id: ' + routeId);
    var opts = options || {};
    var params = opts.params || {};
    var body = opts.body;
    var check = validate(routeId, params, body);
    if (!check.ok) throw new Error(check.error);
    var url = buildUrl(routeId, params);
    var fetchOpts = { method: route.method };
    if (typeof body !== 'undefined' && body !== null && (route.method === 'POST' || route.method === 'PATCH')) {
      fetchOpts.body = body;
    }
    var apiFetchFn = null;
    try { if (host && typeof host.apiFetch === 'function') apiFetchFn = host.apiFetch; } catch (e) {}
    if (!apiFetchFn) throw new Error('tk.apiFetch is not available');
    var result = await apiFetchFn(url, fetchOpts);
    if (result === undefined || result === null) return null;
    if (typeof result === 'string') {
      if (!result.trim()) return null;
      try { return JSON.parse(result); } catch (e) { return result; }
    }
    if (typeof result === 'object' && typeof result.json === 'function' && typeof result.ok !== 'undefined') {
      if (result.status === 204) return null;
      try { return await result.json(); } catch (e) { return null; }
    }
    return result;
  }

  var tkBridge = {
    ROUTES: ROUTES,
    routes: ROUTES,
    buildUrl: buildUrl,
    request: request,
    validate: validate,
    health: function () { return request('health'); },
    list_todos: function () { return request('list_todos'); },
    create_todo: function (body) { return request('create_todo', { body: body }); },
    update_todo: function (params, body) { return request('update_todo', { params: params, body: body }); },
    delete_todo: function (params) { return request('delete_todo', { params: params }); }
  };

  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('list_todos', '/api/todos', { todos: 'array' }, 'list_todos', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('create_todo', '/api/todos', { title: 'string' }, 'create_todo', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('update_todo', '/api/todos/:id', { done: 'boolean', id: 'int' }, 'update_todo', { method: 'PATCH' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('delete_todo', '/api/todos/:id', { id: 'int' }, 'delete_todo', { method: 'DELETE' }); } } catch (e) {}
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
