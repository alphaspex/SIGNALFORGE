(function () {
  'use strict';
  var tk = window.tk || {};
  window.tk = tk;
  var existing = window.bridge || {};

  var ENDPOINTS = {
    list_projects: { url: '/api/projects', method: 'GET', route_id: 'list_projects', schema: { authorization: 'string?' } },
    create_project: { url: '/api/projects', method: 'POST', route_id: 'create_project', schema: { authorization: 'string?', name: 'string' } },
    add_member: { url: '/api/projects/:id/members', method: 'POST', route_id: 'add_member', schema: { authorization: 'string?', id: 'string', user_id: 'int?', member_id: 'int?' } },
    remove_member: { url: '/api/projects/:id/members', method: 'DELETE', route_id: 'remove_member', schema: { authorization: 'string?', id: 'string', user_id: 'int?', member_id: 'int?' } },
    list_users: { url: '/api/users', method: 'GET', route_id: 'list_users', schema: { authorization: 'string?', token: 'string?' } },
    get_me: { url: '/api/me', method: 'GET', route_id: 'get_me', schema: { authorization: 'string?', token: 'string?' } },
    health: { url: '/health', method: 'GET', route_id: 'health', schema: {} }
  };

  try {
    if (typeof tk.registerEndpoint === 'function') {
      Object.keys(ENDPOINTS).forEach(function (name) {
        var ep = ENDPOINTS[name];
        tk.registerEndpoint(name, ep.url, ep.schema, ep.route_id, { method: ep.method });
      });
    }
  } catch (e) {}
  try {
    if (typeof tk.registerRoute === 'function') {
      Object.keys(ENDPOINTS).forEach(function (name) {
        tk.registerRoute(name, name);
      });
    }
  } catch (e) {}
  try {
    if (typeof tk.registerValidator === 'function') {
      tk.registerValidator(function (payload, signal) {
        if (signal === 'create_project') {
          var n = payload && payload.body && payload.body.name;
          if (!n || typeof n !== 'string' || !n.trim()) return { ok: false, error: 'name required' };
        }
        if ((signal === 'add_member' || signal === 'remove_member')) {
          var id = payload && payload.params && payload.params.id;
          var uid = payload && payload.body && payload.body.user_id;
          if (id === undefined || id === null || String(id) === '') return { ok: false, error: 'id required' };
          if (uid === undefined || uid === null) return { ok: false, error: 'user_id required' };
        }
        return { ok: true };
      });
    }
  } catch (e) {}

  function getToken() {
    try {
      if (tk && typeof tk.getState === 'function') {
        var t = tk.getState('auth_token');
        if (t) return t;
      }
    } catch (e) {}
    try { return localStorage.getItem('tk_auth_token'); } catch (e) { return null; }
  }

  function getBase() {
    try {
      if (tk && typeof tk.getApiBaseUrl === 'function') return tk.getApiBaseUrl() || '';
    } catch (e) {}
    return '';
  }

  function substitute(path, params) {
    var out = path;
    if (params) {
      Object.keys(params).forEach(function (k) {
        out = out.split(':' + k).join(encodeURIComponent(String(params[k])));
      });
    }
    return out;
  }

  async function fallbackFetch(path, options) {
    var headers = { 'Content-Type': 'application/json', 'Accept': 'application/json' };
    if (options && options.headers) {
      Object.keys(options.headers).forEach(function (k) { headers[k] = options.headers[k]; });
    }
    var token = getToken();
    if (token && !headers.Authorization && !headers.authorization) headers.Authorization = 'Bearer ' + token;
    var fetchOpts = { method: (options && options.method) || 'GET', headers: headers };
    if (options && options.body !== undefined && options.body !== null) {
      fetchOpts.body = typeof options.body === 'string' ? options.body : JSON.stringify(options.body);
    }
    var res = await fetch(getBase() + path, fetchOpts);
    var text = '';
    try { text = await res.text(); } catch (e) { text = ''; }
    var data = null;
    if (text) { try { data = JSON.parse(text); } catch (e) { data = text; } }
    if (!res.ok) {
      var msg = (data && (data.error || data.message)) || ('Request failed: ' + res.status);
      var err = new Error(msg);
      err.status = res.status;
      err.statusCode = res.status;
      err.data = data;
      err.message = msg;
      throw err;
    }
    if (res.status === 204 || !text) return null;
    return data;
  }

  async function request(name, opts) {
    var ep = ENDPOINTS[name];
    if (!ep) throw new Error('Unknown endpoint: ' + name);
    var o = opts || {};
    var params = o.params || {};
    var body = (o.body !== undefined ? o.body : null);
    var path = substitute(ep.url, params);
    var options = { method: ep.method, headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' } };
    if (body !== null && body !== undefined) options.body = body;
    var currentTk = window.tk || tk;
    if (currentTk && typeof currentTk.apiFetch === 'function') {
      return currentTk.apiFetch(path, options);
    }
    return fallbackFetch(path, options);
  }

  function normalizeOpts(arg, fallbackParams, fallbackBody) {
    if (!arg || typeof arg !== 'object') return { params: fallbackParams || {}, body: fallbackBody !== undefined ? fallbackBody : null };
    if (arg.params !== undefined || arg.body !== undefined) {
      return { params: arg.params || fallbackParams || {}, body: arg.body !== undefined ? arg.body : (fallbackBody !== undefined ? fallbackBody : null) };
    }
    return { params: fallbackParams || {}, body: fallbackBody !== undefined ? fallbackBody : null };
  }

  var bridge = existing;
  bridge.request = request;
  bridge.list_projects = function (opts) { return request('list_projects', normalizeOpts(opts, {}, null)); };
  bridge.create_project = function (opts) {
    var body = null;
    if (typeof opts === 'string') body = { name: opts };
    else if (opts && opts.body && opts.body.name !== undefined) body = opts.body;
    else if (opts && typeof opts.name === 'string') body = { name: opts.name };
    else body = (opts && opts.body) || null;
    return request('create_project', { params: (opts && opts.params) || {}, body: body });
  };
  bridge.add_member = function (opts, userIdArg) {
    var params = {}, body = {};
    if (opts && opts.params) params = opts.params;
    else if (opts && opts.id !== undefined) params = { id: String(opts.id) };
    else if (opts !== undefined && opts !== null && typeof opts !== 'object') params = { id: String(opts) };
    if (opts && opts.body && opts.body.user_id !== undefined) body = opts.body;
    else if (opts && opts.user_id !== undefined) body = { user_id: opts.user_id };
    else if (userIdArg !== undefined) body = { user_id: userIdArg };
    if (params.id !== undefined) params.id = String(params.id);
    return request('add_member', { params: params, body: body });
  };
  bridge.remove_member = function (opts, userIdArg) {
    var params = {}, body = {};
    if (opts && opts.params) params = opts.params;
    else if (opts && opts.id !== undefined) params = { id: String(opts.id) };
    else if (opts !== undefined && opts !== null && typeof opts !== 'object') params = { id: String(opts) };
    if (opts && opts.body && opts.body.user_id !== undefined) body = opts.body;
    else if (opts && opts.user_id !== undefined) body = { user_id: opts.user_id };
    else if (userIdArg !== undefined) body = { user_id: userIdArg };
    if (params.id !== undefined) params.id = String(params.id);
    return request('remove_member', { params: params, body: body });
  };
  bridge.list_users = function (opts) { return request('list_users', normalizeOpts(opts, {}, null)); };
  bridge.get_me = function (opts) { return request('get_me', normalizeOpts(opts, {}, null)); };
  bridge.health = function (opts) { return request('health', normalizeOpts(opts, {}, null)); };
  bridge.endpoints = ENDPOINTS;

  window.bridge = bridge;
})();
