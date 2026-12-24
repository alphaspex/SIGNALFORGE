(function () {
  'use strict';
  /* Testament: Rebuilt shared bridge for auth/projects/tasks/comments. request(routeId,{params,body,query}) uses PLAIN STRING route_id literals only in named methods, never objects. normalizeRouteId defensively extracts string route_id only if object passed externally, never coerces object to key. Path params String()+encodeURIComponent. Uses tk.apiFetch/getApiBaseUrl so Bearer + configurable base apply. No hardcoded host. */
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
    health: { method: 'GET', url: '/health', route_id: 'health', schema: {} },
    register: { method: 'POST', url: '/api/auth/register', route_id: 'register', schema: { email: 'string?', name: 'string?', password: 'string?' } },
    login: { method: 'POST', url: '/api/auth/login', route_id: 'login', schema: { email: 'string?', password: 'string?' } },
    get_me: { method: 'GET', url: '/api/me', route_id: 'get_me', schema: { authorization: 'string?', token: 'string?' } },
    list_users: { method: 'GET', url: '/api/users', route_id: 'list_users', schema: { authorization: 'string?', token: 'string?' } },
    list_projects: { method: 'GET', url: '/api/projects', route_id: 'list_projects', schema: { authorization: 'string?' } },
    create_project: { method: 'POST', url: '/api/projects', route_id: 'create_project', schema: { authorization: 'string?', name: 'string' } },
    add_member: { method: 'POST', url: '/api/projects/:id/members', route_id: 'add_member', schema: { authorization: 'string?', id: 'string', user_id: 'int?', member_id: 'int?' } },
    remove_member: { method: 'DELETE', url: '/api/projects/:id/members', route_id: 'remove_member', schema: { authorization: 'string?', id: 'string', user_id: 'int?', member_id: 'int?' } },
    list_tasks: { method: 'GET', url: '/api/projects/:id/tasks', route_id: 'list_tasks', schema: { authorization: 'string?', id: 'string?', project_id: 'string?', query: 'dict?', body: 'dict?' } },
    create_task: { method: 'POST', url: '/api/projects/:id/tasks', route_id: 'create_task', schema: { authorization: 'string?', id: 'string?', project_id: 'string?', query: 'dict?', body: 'dict?' } },
    update_task: { method: 'PATCH', url: '/api/tasks/:id', route_id: 'update_task', schema: { authorization: 'string?', id: 'string?', task_id: 'string?', body: 'dict?' } },
    delete_task: { method: 'DELETE', url: '/api/tasks/:id', route_id: 'delete_task', schema: { authorization: 'string?', id: 'string?', task_id: 'string?', body: 'dict?' } },
    list_comments: { method: 'GET', url: '/api/tasks/:id/comments', route_id: 'list_comments', schema: { authorization: 'string?', id: 'string', body: 'string?' } },
    create_comment: { method: 'POST', url: '/api/tasks/:id/comments', route_id: 'create_comment', schema: { authorization: 'string?', id: 'string', body: 'string?' } }
  };

  function normalizeRouteId(routeId) {
    if (typeof routeId === 'string' && routeId) return routeId;
    if (routeId !== null && typeof routeId === 'object') {
      var cand = routeId.route_id || routeId.id || routeId.from || routeId.to;
      if (typeof cand === 'string' && cand) return cand;
    }
    throw new Error('request(routeId, options): expected string route_id, received ' + (routeId === null ? 'null' : typeof routeId));
  }

  function getApiBaseUrl() {
    try { if (host && typeof host.getApiBaseUrl === 'function') return String(host.getApiBaseUrl() || '').replace(/\/+$/, ''); } catch (e) {}
    var base = '';
    try { base = (typeof window !== 'undefined' && (window.TK_API_BASE_URL || window.__API_BASE_URL__ || window.API_BASE_URL)) || ''; } catch (e) {}
    if (!base) { try { base = localStorage.getItem('tk_api_base_url') || ''; } catch (e) {} }
    if (!base) { try { if (host && typeof host.getState === 'function') base = host.getState('api_base_url') || ''; } catch (e) {} }
    return String(base || '').replace(/\/+$/, '');
  }

  function buildUrl(routeIdInput, params, query) {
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
    if (query && typeof query === 'object') {
      var parts = [];
      Object.keys(query).forEach(function (k) {
        var v = query[k];
        if (v === undefined || v === null || v === '') return;
        parts.push(encodeURIComponent(k) + '=' + encodeURIComponent(String(v)));
      });
      if (parts.length) url += '?' + parts.join('&');
    }
    return url;
  }

  function isNonEmptyString(v) { return typeof v === 'string' && v.trim().length > 0; }
  function isIntLike(v) { return (typeof v === 'number' && isFinite(v) && Math.floor(v) === v) || (typeof v === 'string' && /^\d+$/.test(v.trim())); }

  function validate(routeIdInput, params, body) {
    var routeId = normalizeRouteId(routeIdInput);
    var b = body || {};
    if (routeId === 'register') {
      if (!isNonEmptyString(b.name) || !isNonEmptyString(b.email) || !isNonEmptyString(b.password)) return { ok: false, error: 'name, email and password required' };
    }
    if (routeId === 'login') {
      if (!isNonEmptyString(b.email) || !isNonEmptyString(b.password)) return { ok: false, error: 'email and password required' };
    }
    if (routeId === 'create_project') {
      if (!isNonEmptyString(b.name)) return { ok: false, error: 'name required' };
    }
    if (routeId === 'add_member' || routeId === 'remove_member') {
      var uid = (typeof b.user_id !== 'undefined' && b.user_id !== null) ? b.user_id : b.member_id;
      if (!isIntLike(uid)) return { ok: false, error: 'user_id int required' };
    }
    if (routeId === 'create_task') {
      if (!isNonEmptyString(b.title)) return { ok: false, error: 'title required' };
      if (typeof b.status !== 'undefined' && b.status !== null && b.status !== '' && ['todo','doing','done'].indexOf(b.status) === -1) return { ok: false, error: 'status must be todo, doing or done' };
    }
    if (routeId === 'update_task') {
      if (!isIntLike(b.version)) return { ok: false, error: 'version int required' };
      if (typeof b.title !== 'undefined' && b.title !== null && !isNonEmptyString(b.title)) return { ok: false, error: 'title must be non-empty if provided' };
      if (typeof b.status !== 'undefined' && b.status !== null && b.status !== '' && ['todo','doing','done'].indexOf(b.status) === -1) return { ok: false, error: 'status must be todo, doing or done' };
    }
    if (routeId === 'create_comment') {
      if (!isNonEmptyString(b.body)) return { ok: false, error: 'body required' };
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
    var query = opts.query;
    var check = validate(routeId, params, body);
    if (!check.ok) throw new Error(check.error);
    var url = buildUrl(routeId, params, query);
    var hasBody = typeof body !== 'undefined' && body !== null && (route.method === 'POST' || route.method === 'PATCH' || route.method === 'DELETE');
    var fetchOpts = { method: route.method };
    if (hasBody) fetchOpts.body = body;
    var apiFetchFn = null;
    try { if (host && typeof host.apiFetch === 'function') apiFetchFn = host.apiFetch; } catch (e) {}
    if (apiFetchFn) {
      var result = await apiFetchFn(url, fetchOpts);
      if (result === undefined || result === null) return null;
      if (typeof result === 'string') { if (!result.trim()) return null; try { return JSON.parse(result); } catch (e) { return result; } }
      if (typeof result === 'object' && typeof result.json === 'function' && typeof result.ok !== 'undefined') {
        if (result.status === 204) return null;
        if (!result.ok) { var em = 'Request failed with status ' + result.status; try { var ed = await result.clone().json(); if (ed && ed.message) em = ed.message; else if (ed && ed.error) em = ed.error; } catch (e) {} var err = new Error(em); err.status = result.status; throw err; }
        try { return await result.json(); } catch (e) { return null; }
      }
      return result;
    }
    if (typeof fetch !== 'function') throw new Error('tk.apiFetch is not available');
    var fullUrl = getApiBaseUrl() + url;
    var fo = { method: route.method, headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' } };
    if (hasBody) fo.body = typeof body === 'string' ? body : JSON.stringify(body);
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

  function memberBody(payload) {
    var p = payload || {};
    var uid = (typeof p.user_id !== 'undefined' && p.user_id !== null) ? p.user_id : p.member_id;
    if (typeof uid === 'string' && /^\d+$/.test(uid.trim())) uid = parseInt(uid, 10);
    return { user_id: uid };
  }
  function idOf(v) { return (v !== null && typeof v === 'object') ? v.id : v; }

  var tkBridge = {
    ROUTES: ROUTES,
    routes: ROUTES,
    buildUrl: buildUrl,
    normalizeRouteId: normalizeRouteId,
    request: wrappedRequest,
    validate: validate,
    getApiBaseUrl: getApiBaseUrl,
    health: function () { return request('health', {}); },
    register: function (payload) { return request('register', { body: payload || {} }); },
    login: function (payload) { return request('login', { body: payload || {} }); },
    get_me: function () { return request('get_me', {}); },
    list_users: function () { return request('list_users', {}); },
    list_projects: function () { return request('list_projects', {}); },
    create_project: function (payload) { return request('create_project', { body: payload || {} }); },
    add_member: function (projectId, payload) { return request('add_member', { params: { id: String(idOf(projectId)) }, body: memberBody(payload) }); },
    remove_member: function (projectId, payload) { return request('remove_member', { params: { id: String(idOf(projectId)) }, body: memberBody(payload) }); },
    list_tasks: function (projectId, query) { return request('list_tasks', { params: { id: String(idOf(projectId)) }, query: query || {} }); },
    create_task: function (projectId, payload) { return request('create_task', { params: { id: String(idOf(projectId)) }, body: payload || {} }); },
    update_task: function (taskId, payload) { return request('update_task', { params: { id: String(idOf(taskId)) }, body: payload || {} }); },
    delete_task: function (taskId) { return request('delete_task', { params: { id: String(idOf(taskId)) } }); },
    list_comments: function (taskId) { return request('list_comments', { params: { id: String(idOf(taskId)) } }); },
    create_comment: function (taskId, payload) { return request('create_comment', { params: { id: String(idOf(taskId)) }, body: payload || {} }); }
  };
  if (prevBridge) { try { Object.keys(prevBridge).forEach(function (k) { if (!(k in tkBridge)) tkBridge[k] = prevBridge[k]; }); } catch (e) {} tkBridge.request = wrappedRequest; }

  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('health', '/health', {}, 'health', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('register', '/api/auth/register', { email: 'string?', name: 'string?', password: 'string?' }, 'register', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('login', '/api/auth/login', { email: 'string?', password: 'string?' }, 'login', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('get_me', '/api/me', { authorization: 'string?', token: 'string?' }, 'get_me', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('list_users', '/api/users', { authorization: 'string?', token: 'string?' }, 'list_users', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('list_projects', '/api/projects', { authorization: 'string?' }, 'list_projects', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('create_project', '/api/projects', { authorization: 'string?', name: 'string' }, 'create_project', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('add_member', '/api/projects/:id/members', { authorization: 'string?', id: 'string', user_id: 'int?', member_id: 'int?' }, 'add_member', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('remove_member', '/api/projects/:id/members', { authorization: 'string?', id: 'string', user_id: 'int?', member_id: 'int?' }, 'remove_member', { method: 'DELETE' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('list_tasks', '/api/projects/:id/tasks', { authorization: 'string?', id: 'string?', project_id: 'string?', query: 'dict?', body: 'dict?' }, 'list_tasks', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('create_task', '/api/projects/:id/tasks', { authorization: 'string?', id: 'string?', project_id: 'string?', query: 'dict?', body: 'dict?' }, 'create_task', { method: 'POST' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('update_task', '/api/tasks/:id', { authorization: 'string?', id: 'string?', task_id: 'string?', body: 'dict?' }, 'update_task', { method: 'PATCH' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('delete_task', '/api/tasks/:id', { authorization: 'string?', id: 'string?', task_id: 'string?', body: 'dict?' }, 'delete_task', { method: 'DELETE' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('list_comments', '/api/tasks/:id/comments', { authorization: 'string?', id: 'string', body: 'string?' }, 'list_comments', { method: 'GET' }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') { tk.registerEndpoint('create_comment', '/api/tasks/:id/comments', { authorization: 'string?', id: 'string', body: 'string?' }, 'create_comment', { method: 'POST' }); } } catch (e) {}

  var routeNames = ['health','register','login','get_me','list_users','list_projects','create_project','add_member','remove_member','list_tasks','create_task','update_task','delete_task','list_comments','create_comment'];
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') { routeNames.forEach(function (n) { tk.registerRoute(n, n); }); } } catch (e) {}
  try { if (host && typeof host.registerRoute === 'function' && host !== (typeof tk !== 'undefined' ? tk : null)) { routeNames.forEach(function (n) { host.registerRoute(n, n); }); } } catch (e) {}
  try { if (typeof tk !== 'undefined' && tk && typeof tk.registerValidator === 'function') { tk.registerValidator(function (payload, signal) { var p = payload || {}; var routeId = signal || p.route_id || p.signal; if (ROUTES[routeId]) return validate(routeId, p.params || p, p.body || p); return { ok: true }; }); } } catch (e) {}
  try { if (host && typeof host.registerValidator === 'function' && host !== (typeof tk !== 'undefined' ? tk : null)) { host.registerValidator(function (payload, signal) { var p = payload || {}; var routeId = signal || p.route_id || p.signal; if (ROUTES[routeId]) return validate(routeId, p.params || p, p.body || p); return { ok: true }; }); } } catch (e) {}
  try { if (typeof window !== 'undefined') { window.tkBridge = tkBridge; window.TkBridge = tkBridge; } } catch (e) {}
  try { host.bridge = tkBridge; } catch (e) {}
  try { if (typeof window !== 'undefined' && window.tk) window.tk.bridge = tkBridge; } catch (e) {}
})();
