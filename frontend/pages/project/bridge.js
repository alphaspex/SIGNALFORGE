(function () {
  'use strict';
  var tk = (typeof window !== 'undefined' && window.tk) ? window.tk : (typeof tk !== 'undefined' ? tk : null);
  function getState(key) {
    if (tk && typeof tk.getState === 'function') { try { return tk.getState(key); } catch (e) { return undefined; } }
    return undefined;
  }
  function setState(key, value) {
    if (tk && typeof tk.setState === 'function') { try { tk.setState(key, value); } catch (e) {} }
  }
  function apiBase() {
    var base = getState('apiBaseUrl') || '';
    if (typeof base === 'string' && base.length > 1 && base.charAt(base.length - 1) === '/') base = base.slice(0, -1);
    return base || '';
  }
  function buildQuery(params) {
    var qs = new URLSearchParams();
    if (!params) return '';
    Object.keys(params).forEach(function (k) { var v = params[k]; if (v !== undefined && v !== null && v !== '') qs.set(k, String(v)); });
    var s = qs.toString();
    return s ? ('?' + s) : '';
  }
  async function request(method, path, body) {
    var token = getState('token');
    var headers = {};
    if (token) headers['Authorization'] = 'Bearer ' + token;
    var options = { method: method, headers: headers };
    if (body !== undefined && body !== null) { headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
    var url = apiBase() + path;
    var res = await fetch(url, options);
    var parsed = null; var text = '';
    try { text = await res.text(); } catch (e) { text = ''; }
    if (text) { try { parsed = JSON.parse(text); } catch (e) { parsed = text; } }
    if (!res.ok) {
      if (res.status === 401) setState('token', null);
      var msg = (parsed && typeof parsed === 'object' && parsed.error) ? String(parsed.error) : ('Request failed with status ' + res.status);
      var err = new Error(msg); err.status = res.status; err.body = parsed; err.data = parsed; throw err;
    }
    return parsed;
  }
  function pickTaskBody(body, includeVersion) {
    var b = body || {}; var out = {};
    if (includeVersion) out.version = b.version;
    if (b.title !== undefined) out.title = b.title;
    if (b.description !== undefined) out.description = b.description;
    if (b.status !== undefined) out.status = b.status;
    if (b.assignee_id !== undefined) out.assignee_id = b.assignee_id === '' ? null : b.assignee_id;
    if (b.due_date !== undefined) out.due_date = b.due_date === '' ? null : b.due_date;
    return out;
  }
  var ProjectBridge = {
    async authMe() { return request('GET', '/api/me'); },
    async projectsList() { return request('GET', '/api/projects'); },
    async usersList() { return request('GET', '/api/users'); },
    async tasksList(projectId, query) {
      var q = query || {}; var params = {};
      if (q.status !== undefined && q.status !== null && q.status !== '') params.status = q.status;
      if (q.assignee_id !== undefined && q.assignee_id !== null && q.assignee_id !== '') params.assignee_id = q.assignee_id;
      if (q.search !== undefined && q.search !== null && q.search !== '') params.search = q.search;
      if (q.q !== undefined && q.q !== null && q.q !== '') params.q = q.q;
      if (q.page !== undefined && q.page !== null && q.page !== '') params.page = q.page;
      if (q.limit !== undefined && q.limit !== null && q.limit !== '') params.limit = q.limit;
      return request('GET', '/api/projects/' + encodeURIComponent(projectId) + '/tasks' + buildQuery(params));
    },
    async tasksCreate(projectId, body) { return request('POST', '/api/projects/' + encodeURIComponent(projectId) + '/tasks', pickTaskBody(body, false)); },
    async tasksUpdate(taskId, body) { return request('PATCH', '/api/tasks/' + encodeURIComponent(taskId), pickTaskBody(body, true)); },
    async tasksDelete(taskId) { return request('DELETE', '/api/tasks/' + encodeURIComponent(taskId)); },
    async commentsList(taskId, query) {
      var q = query || {};
      var params = { page: q.page !== undefined && q.page !== null && q.page !== '' ? q.page : 1, limit: q.limit !== undefined && q.limit !== null && q.limit !== '' ? q.limit : 50 };
      return request('GET', '/api/tasks/' + encodeURIComponent(taskId) + '/comments' + buildQuery(params));
    },
    async commentsCreate(taskId, body) {
      var b = body || {};
      var payload = typeof b === 'string' ? { body: b } : { body: b.body };
      return request('POST', '/api/tasks/' + encodeURIComponent(taskId) + '/comments', payload);
    }
  };
  if (typeof window !== 'undefined') window.ProjectBridge = ProjectBridge;
  if (tk) {
    if (typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('authMe', '/api/me', { type: 'object', properties: {} }, 'auth_me', { method: 'GET' });
      tk.registerEndpoint('projectsList', '/api/projects', { type: 'object', properties: {} }, 'projects_list', { method: 'GET' });
      tk.registerEndpoint('usersList', '/api/users', { type: 'object', properties: {} }, 'users_list', { method: 'GET' });
      tk.registerEndpoint('tasksList', '/api/projects/:id/tasks', { type: 'object', properties: { status: { type: 'string' }, assignee_id: { type: 'integer' }, search: { type: 'string' }, q: { type: 'string' }, page: { type: 'integer' }, limit: { type: 'integer' } } }, 'tasks_list', { method: 'GET' });
      tk.registerEndpoint('tasksCreate', '/api/projects/:id/tasks', { type: 'object', properties: { title: { type: 'string' }, description: { type: 'string' }, status: { type: 'string' }, assignee_id: { type: ['integer', 'null'] }, due_date: { type: ['string', 'null'] } } }, 'tasks_create', { method: 'POST' });
      tk.registerEndpoint('tasksUpdate', '/api/tasks/:id', { type: 'object', properties: { version: { type: 'integer' }, title: { type: 'string' }, description: { type: 'string' }, status: { type: 'string' }, assignee_id: { type: ['integer', 'null'] }, due_date: { type: ['string', 'null'] } } }, 'tasks_update', { method: 'PATCH' });
      tk.registerEndpoint('tasksDelete', '/api/tasks/:id', { type: 'object', properties: {} }, 'tasks_delete', { method: 'DELETE' });
      tk.registerEndpoint('commentsList', '/api/tasks/:id/comments', { type: 'object', properties: { page: { type: 'integer' }, limit: { type: 'integer' } } }, 'comments_list', { method: 'GET' });
      tk.registerEndpoint('commentsCreate', '/api/tasks/:id/comments', { type: 'object', properties: { body: { type: 'string' } } }, 'comments_create', { method: 'POST' });
    }
    if (typeof tk.registerRoute === 'function') {
      tk.registerRoute('authMe', 'authMe');
      tk.registerRoute('projectsList', 'projectsList');
      tk.registerRoute('usersList', 'usersList');
      tk.registerRoute('tasksList', 'tasksList');
      tk.registerRoute('tasksCreate', 'tasksCreate');
      tk.registerRoute('tasksUpdate', 'tasksUpdate');
      tk.registerRoute('tasksDelete', 'tasksDelete');
      tk.registerRoute('commentsList', 'commentsList');
      tk.registerRoute('commentsCreate', 'commentsCreate');
    }
    if (typeof tk.registerValidator === 'function') {
      tk.registerValidator(function (payload, signal) {
        if (signal === 'tasksCreate' || signal === 'tasks_create') { if (!payload || !payload.title || !String(payload.title).trim()) return { ok: false, error: 'title is required' }; }
        if (signal === 'tasksUpdate' || signal === 'tasks_update') { if (!payload || typeof payload.version !== 'number') return { ok: false, error: 'version is required' }; }
        if (signal === 'commentsCreate' || signal === 'comments_create') { if (!payload || !payload.body || !String(payload.body).trim()) return { ok: false, error: 'body is required' }; }
        return { ok: true };
      });
    }
  }
})();
