/* Testament: pages/home/bridge.js — Todo App home page bridge. Verified surgical edit: wires actions.js signals health/list_todos/create_todo/update_todo/delete_todo to verified operations/todos routes (route_ids verbatim from server_graph.json): GET /health (health), GET /api/todos (list_todos), POST /api/todos (create_todo), PATCH /api/todos/:id (update_todo), DELETE /api/todos/:id (delete_todo). Registers every endpoint via tk.registerEndpoint, every route via tk.registerRoute, and validators via tk.registerValidator when tk bus is available. Uses pre-existing window.tkBridge.request if present (preserving unrelated shared methods), otherwise same-origin fetch with base from tk.getApiBaseUrl()/window.TK_API_BASE_URL/window.__API_BASE_URL__/window.__TITANKRON_API_BASE__ (default ''), trailing slash trimmed, never hardcodes localhost. Normalizes list/create/update/delete responses, validates title (trimmed, 1-100 chars), done (boolean) and id, and throws Errors preserving HTTP status with server error message. Never touches pages/shared/*, never defines custom elements, never accesses .shadowRoot. */
(function () {
  'use strict';

  var preExistingTkBridge = (typeof window !== 'undefined' && window.tkBridge && typeof window.tkBridge === 'object') ? window.tkBridge : null;
  var preExistingRequest = preExistingTkBridge && typeof preExistingTkBridge.request === 'function' ? preExistingTkBridge.request.bind(preExistingTkBridge) : null;

  function getTk() {
    try { if (typeof tk !== 'undefined' && tk) return tk; } catch (e) { /* ignore */ }
    try { if (typeof window !== 'undefined' && window.tk) return window.tk; } catch (e) { /* ignore */ }
    return null;
  }

  function getApiBaseUrl() {
    try {
      var t = getTk();
      if (t && typeof t.getApiBaseUrl === 'function') {
        var v = t.getApiBaseUrl();
        if (typeof v === 'string') return v.replace(/\/$/, '');
      }
    } catch (e) { /* ignore */ }
    try {
      if (typeof window !== 'undefined') {
        var b = window.TK_API_BASE_URL || window.__API_BASE_URL__ || window.__TITANKRON_API_BASE__ || '';
        return typeof b === 'string' ? b.replace(/\/$/, '') : '';
      }
    } catch (e) { /* ignore */ }
    return '';
  }

  function makeError(message, status, data) {
    var err = new Error(message || 'Request failed');
    if (status !== undefined && status !== null) err.status = status;
    if (data !== undefined) err.data = data;
    return err;
  }

  function serverMessage(data, fallback) {
    if (data && typeof data === 'object') {
      if (typeof data.error === 'string' && data.error) return data.error;
      if (typeof data.message === 'string' && data.message) return data.message;
      if (data.error && typeof data.error.message === 'string') return data.error.message;
    }
    if (typeof data === 'string' && data) return data;
    return fallback;
  }

  function unwrap(result) {
    if (result && typeof result === 'object' && !Array.isArray(result) && 'data' in result && ('ok' in result || 'status' in result)) {
      if (result.ok === false) {
        throw makeError(serverMessage(result.data, 'Request failed with status ' + (result.status || '')), result.status, result.data);
      }
      return result.data;
    }
    return result;
  }

  async function fetchRequest(routeId, method, path, body) {
    var url = getApiBaseUrl() + path;
    var opts = { method: method, headers: { 'Accept': 'application/json' } };
    if (body !== undefined && body !== null && method !== 'GET' && method !== 'DELETE') {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    var res;
    try {
      res = await fetch(url, opts);
    } catch (e) {
      throw makeError(e && e.message ? e.message : 'Network request failed', undefined, null);
    }
    var data = null;
    var text = '';
    try { text = await res.text(); } catch (e) { text = ''; }
    if (text) {
      try { data = JSON.parse(text); } catch (e) { data = text; }
    }
    if (!res.ok) {
      throw makeError(serverMessage(data, res.statusText || ('Request failed with status ' + res.status)), res.status, data);
    }
    return data;
  }

  async function request(routeId, method, path, body) {
    if (preExistingRequest) {
      var result;
      try {
        result = await preExistingRequest({ route_id: routeId, method: method, path: path, body: body || null });
      } catch (e) {
        if (e && (e.status !== undefined || e.status !== null)) throw e;
        try {
          result = await preExistingRequest(method, path, body || null);
        } catch (e2) {
          if (e2 && (e2.status !== undefined || e2.status !== null)) throw e2;
          throw e;
        }
      }
      return unwrap(result);
    }
    var t = getTk();
    if (t && typeof t.request === 'function') {
      var r2 = await t.request({ route_id: routeId, method: method, path: path, body: body || null });
      return unwrap(r2);
    }
    return fetchRequest(routeId, method, path, body);
  }

  function normalizeId(id) {
    if (id === undefined || id === null || id === '') throw makeError('Todo id is required.', 400, null);
    var n = Number(id);
    if (!isNaN(n) && String(id).trim() !== '' && Number.isFinite(n)) return n;
    return String(id);
  }

  function extractIdAndBody(id, body) {
    if (id && typeof id === 'object' && !Array.isArray(id)) {
      var b = Object.assign({}, id);
      var extracted = b.id;
      delete b.id;
      return { id: extracted, body: Object.keys(b).length ? b : (body || {}) };
    }
    return { id: id, body: body || {} };
  }

  async function health() {
    var data = await request('health', 'GET', '/health', null);
    return data;
  }

  async function list_todos() {
    var data = await request('list_todos', 'GET', '/api/todos', null);
    if (Array.isArray(data)) return data;
    if (data && Array.isArray(data.todos)) return data.todos;
    if (data && Array.isArray(data.data)) return data.data;
    if (data && data.data && Array.isArray(data.data.todos)) return data.data.todos;
    if (data && Array.isArray(data.rows)) return data.rows;
    return [];
  }

  async function create_todo(body) {
    var titleRaw = '';
    if (typeof body === 'string') titleRaw = body;
    else if (body && typeof body.title === 'string') titleRaw = body.title;
    var title = titleRaw.trim();
    if (!title) throw makeError('Title is required.', 400, null);
    if (title.length > 100) throw makeError('Title must be 100 characters or fewer.', 400, null);
    var data = await request('create_todo', 'POST', '/api/todos', { title: title });
    if (data && typeof data === 'object' && 'todo' in data && data.todo) return data.todo;
    return data;
  }

  async function update_todo(id, body) {
    var ex = extractIdAndBody(id, body);
    var nid = normalizeId(ex.id);
    var b = ex.body || {};
    if (typeof b.done !== 'boolean') throw makeError('done must be a boolean.', 400, null);
    var path = '/api/todos/' + encodeURIComponent(String(nid));
    var data = await request('update_todo', 'PATCH', path, { done: b.done });
    if (data && typeof data === 'object' && 'todo' in data && data.todo) return data.todo;
    return data;
  }

  async function delete_todo(id, body) {
    var ex = extractIdAndBody(id, body);
    var nid = normalizeId(ex.id);
    var path = '/api/todos/' + encodeURIComponent(String(nid));
    var data = await request('delete_todo', 'DELETE', path, null);
    return data;
  }

  var api = {
    health: health,
    checkHealth: health,
    getHealth: health,
    list_todos: list_todos,
    listTodos: list_todos,
    getTodos: list_todos,
    fetchTodos: list_todos,
    list: list_todos,
    create_todo: create_todo,
    createTodo: create_todo,
    addTodo: create_todo,
    create: create_todo,
    update_todo: update_todo,
    updateTodo: update_todo,
    toggleTodo: update_todo,
    update: update_todo,
    delete_todo: delete_todo,
    deleteTodo: delete_todo,
    removeTodo: delete_todo,
    delete: delete_todo,
    request: function (a, b, c) {
      if (a && typeof a === 'object') return request(a.route_id || '', a.method || 'GET', a.path || a.url || '/', a.body || null);
      return request('', String(a || 'GET'), String(b || '/'), c || null);
    },
    getApiBaseUrl: getApiBaseUrl
  };

  try {
    if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('health', '/health', { status: 'string' }, 'health', { method: 'GET' });
      tk.registerEndpoint('list_todos', '/api/todos', { todos: 'array' }, 'list_todos', { method: 'GET' });
      tk.registerEndpoint('create_todo', '/api/todos', { title: 'string' }, 'create_todo', { method: 'POST' });
      tk.registerEndpoint('update_todo', '/api/todos/:id', { done: 'boolean', id: 'int' }, 'update_todo', { method: 'PATCH' });
      tk.registerEndpoint('delete_todo', '/api/todos/:id', { id: 'int' }, 'delete_todo', { method: 'DELETE' });
    }
  } catch (e) { /* ignore registration errors; direct bridge functions still work */ }

  try {
    if (typeof tk !== 'undefined' && tk && typeof tk.registerRoute === 'function') {
      tk.registerRoute('health', 'health');
      tk.registerRoute('list_todos', 'list_todos');
      tk.registerRoute('create_todo', 'create_todo');
      tk.registerRoute('update_todo', 'update_todo');
      tk.registerRoute('delete_todo', 'delete_todo');
    }
  } catch (e) { /* ignore */ }

  try {
    if (typeof tk !== 'undefined' && tk && typeof tk.registerValidator === 'function') {
      tk.registerValidator(function (payload, signal) {
        var p = payload || {};
        if (signal === 'create_todo') {
          var t = typeof p.title === 'string' ? p.title.trim() : '';
          if (!t || t.length > 100) return { ok: false, error: 'Title must be 1-100 characters after trimming.' };
        }
        if (signal === 'update_todo') {
          if (typeof p.done !== 'boolean') return { ok: false, error: 'done must be a boolean.' };
          if (p.id === undefined || p.id === null || p.id === '') return { ok: false, error: 'id is required.' };
        }
        if (signal === 'delete_todo') {
          if (p.id === undefined || p.id === null || p.id === '') return { ok: false, error: 'id is required.' };
        }
        return { ok: true };
      });
    }
  } catch (e) { /* ignore */ }

  try {
    window.TodoBridge = api;
    var merged = {};
    if (preExistingTkBridge) {
      Object.keys(preExistingTkBridge).forEach(function (k) { merged[k] = preExistingTkBridge[k]; });
    }
    Object.keys(api).forEach(function (k) { merged[k] = api[k]; });
    window.tkBridge = merged;
    if (!window.todoBridge) window.todoBridge = api;
    if (!window.TodoBridgeApi) window.TodoBridgeApi = api;
  } catch (e) { /* ignore */ }
})();
