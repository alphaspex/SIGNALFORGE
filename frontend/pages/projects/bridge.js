(function () {
  'use strict';
  var tk = window.tk || window.TitanKron || {};

  function getState(key) {
    try { return typeof tk.getState === 'function' ? tk.getState(key) : (window.__tkState && window.__tkState[key]); } catch (e) { return undefined; }
  }
  function setState(key, value) {
    try { if (typeof tk.setState === 'function') tk.setState(key, value); } catch (e) {}
    try { window.__tkState = window.__tkState || {}; window.__tkState[key] = value; } catch (e) {}
  }
  function emit(name, detail) {
    var evtDetail = detail || {};
    try { window.dispatchEvent(new CustomEvent(name, { detail: evtDetail })); } catch (e) {}
    try { if (typeof tk.dispatch === 'function') tk.dispatch(name, evtDetail); } catch (e) {}
    try { if (typeof tk.emit === 'function') tk.emit(name, evtDetail); } catch (e) {}
  }
  function listen(name, handler) {
    if (typeof tk.on === 'function') {
      tk.on(name, function (detail) { handler(detail || {}); });
    } else if (typeof tk.addEventListener === 'function') {
      tk.addEventListener(name, function (detail) { handler(detail || {}); });
    } else {
      window.addEventListener(name, function (e) { handler((e && e.detail) || {}); });
    }
  }
  function apiBaseUrl() { return getState('apiBaseUrl') || ''; }
  function buildHeaders(hasBody) {
    var headers = {};
    var token = getState('token');
    if (token) headers['Authorization'] = 'Bearer ' + token;
    if (hasBody) headers['Content-Type'] = 'application/json';
    return headers;
  }
  function errMessage(data, status) {
    if (data && typeof data === 'object') {
      if (data.error) return String(data.error);
      if (data.message) return String(data.message);
    }
    if (typeof data === 'string' && data) return data;
    return 'Request failed (' + status + ')';
  }
  async function apiFetch(path, options) {
    var opts = options || {};
    var hasBody = opts.body !== undefined && opts.body !== null;
    var fetchOpts = { method: opts.method || 'GET', headers: buildHeaders(hasBody) };
    if (hasBody) fetchOpts.body = JSON.stringify(opts.body);
    var res = await fetch(apiBaseUrl() + path, fetchOpts);
    var data = null;
    var text = '';
    try { text = await res.text(); } catch (e) {}
    if (text) { try { data = JSON.parse(text); } catch (e) { data = text; } }
    return { status: res.status, ok: res.ok, data: data };
  }

  // Register endpoints verbatim from server_graph.json
  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('auth_me', '/api/me', { type: 'object', properties: { Authorization: { type: 'string' } } }, 'auth_me', { method: 'GET' });
    tk.registerEndpoint('projects_list', '/api/projects', { type: 'object', properties: {} }, 'projects_list', { method: 'GET' });
    tk.registerEndpoint('projects_create', '/api/projects', { type: 'object', properties: { name: { type: 'string' } }, required: ['name'] }, 'projects_create', { method: 'POST' });
    tk.registerEndpoint('users_list', '/api/users', { type: 'object', properties: {} }, 'users_list', { method: 'GET' });
    tk.registerEndpoint('projects_add_member', '/api/projects/:id/members', { type: 'object', properties: { user_id: { type: 'integer' }, email: { type: 'string' } } }, 'projects_add_member', { method: 'POST' });
    tk.registerEndpoint('projects_remove_member', '/api/projects/:id/members', { type: 'object', properties: { user_id: { type: 'integer' } }, required: ['user_id'] }, 'projects_remove_member', { method: 'DELETE' });
  }
  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('auth:me-requested', 'auth_me');
    tk.registerRoute('projects:load-requested', 'projects_list');
    tk.registerRoute('projects:create-requested', 'projects_create');
    tk.registerRoute('users:load-requested', 'users_list');
    tk.registerRoute('projects:add-member-requested', 'projects_add_member');
    tk.registerRoute('projects:remove-member-requested', 'projects_remove_member');
  }
  if (typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) {
      payload = payload || {};
      if (signal === 'projects:create-requested') {
        if (!payload.name || !String(payload.name).trim()) return { ok: false, message: 'Project name is required' };
      }
      if (signal === 'projects:add-member-requested') {
        if (payload.projectId === undefined || payload.projectId === null || payload.projectId === '') return { ok: false, message: 'projectId is required' };
        if ((payload.userId === undefined || payload.userId === null || payload.userId === '') && !payload.email) return { ok: false, message: 'userId or email is required' };
      }
      if (signal === 'projects:remove-member-requested') {
        if (payload.projectId === undefined || payload.projectId === null || payload.projectId === '') return { ok: false, message: 'projectId is required' };
        if (payload.userId === undefined || payload.userId === null || payload.userId === '') return { ok: false, message: 'userId is required' };
      }
      return { ok: true };
    });
  }

  async function loadProjects() {
    try {
      var res = await apiFetch('/api/projects', { method: 'GET' });
      if (!res.ok) throw new Error(errMessage(res.data, res.status));
      var data = res.data || {};
      var items = data.items || data.projects || data || [];
      if (!Array.isArray(items)) items = [];
      emit('projects:loaded', { items: items });
      return items;
    } catch (err) {
      emit('projects:load-error', { message: err && err.message ? err.message : String(err) });
      emit('projects:error', { message: err && err.message ? err.message : String(err) });
    }
  }

  listen('auth:me-requested', async function () {
    try {
      var res = await apiFetch('/api/me', { method: 'GET' });
      if (res.status === 401) {
        setState('token', '');
        setState('currentUser', null);
        try { localStorage.removeItem('token'); } catch (e) {}
        window.location.href = '../auth/auth.html';
        return;
      }
      if (!res.ok) throw new Error(errMessage(res.data, res.status));
      var user = (res.data && res.data.user) || res.data;
      setState('currentUser', user);
      emit('auth:me-loaded', { user: user });
    } catch (err) {
      emit('auth:me-error', { message: err && err.message ? err.message : String(err) });
    }
  });

  listen('projects:load-requested', async function () { await loadProjects(); });

  listen('projects:create-requested', async function (detail) {
    detail = detail || {};
    var name = detail.name ? String(detail.name).trim() : '';
    if (!name) { emit('projects:create-error', { message: 'Project name is required' }); return; }
    try {
      var res = await apiFetch('/api/projects', { method: 'POST', body: { name: name } });
      if (!res.ok) throw new Error(errMessage(res.data, res.status));
      emit('projects:create-loaded', { project: res.data });
      await loadProjects();
    } catch (err) {
      emit('projects:create-error', { message: err && err.message ? err.message : String(err) });
    }
  });

  listen('users:load-requested', async function () {
    try {
      var res = await apiFetch('/api/users', { method: 'GET' });
      if (!res.ok) throw new Error(errMessage(res.data, res.status));
      var data = res.data || {};
      var raw = data.items || data.users || [];
      if (!Array.isArray(raw)) raw = [];
      var items = raw.map(function (u) {
        var out = {};
        if (u && u.id !== undefined) out.id = u.id;
        if (u && u.name !== undefined) out.name = u.name;
        if (u && u.email !== undefined) out.email = u.email;
        if (u && u.role !== undefined) out.role = u.role;
        return out;
      });
      emit('users:loaded', { items: items });
    } catch (err) {
      emit('users:load-error', { message: err && err.message ? err.message : String(err) });
    }
  });

  listen('projects:add-member-requested', async function (detail) {
    detail = detail || {};
    var projectId = detail.projectId;
    var userId = detail.userId;
    var email = detail.email;
    if (projectId === undefined || projectId === null || projectId === '') { emit('projects:member-error', { message: 'projectId is required' }); return; }
    var body;
    if (userId !== undefined && userId !== null && userId !== '') body = { user_id: parseInt(userId, 10) };
    else if (email) body = { email: email };
    else { emit('projects:member-error', { message: 'userId or email is required' }); return; }
    try {
      var path = '/api/projects/:id/members'.replace(':id', encodeURIComponent(String(projectId)));
      var res = await apiFetch(path, { method: 'POST', body: body });
      if (!res.ok) throw new Error(errMessage(res.data, res.status));
      emit('projects:add-member-loaded', { projectId: projectId, userId: userId, email: email, result: res.data });
    } catch (err) {
      emit('projects:member-error', { message: err && err.message ? err.message : String(err) });
    }
  });

  listen('projects:remove-member-requested', async function (detail) {
    detail = detail || {};
    var projectId = detail.projectId;
    var userId = detail.userId;
    if (projectId === undefined || projectId === null || projectId === '') { emit('projects:member-error', { message: 'projectId is required' }); return; }
    if (userId === undefined || userId === null || userId === '') { emit('projects:member-error', { message: 'userId is required' }); return; }
    try {
      var path = '/api/projects/:id/members'.replace(':id', encodeURIComponent(String(projectId)));
      var res = await apiFetch(path, { method: 'DELETE', body: { user_id: parseInt(userId, 10) } });
      if (!res.ok) throw new Error(errMessage(res.data, res.status));
      emit('projects:remove-member-loaded', { projectId: projectId, userId: userId, result: res.data });
    } catch (err) {
      emit('projects:member-error', { message: err && err.message ? err.message : String(err) });
    }
  });
})();
