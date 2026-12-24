/* Testament: pages/home/bridge.js — Todo App home page bridge (light-DOM h1, no shadow). String-route_id fix: TodoBridge/tkBridge named methods list_todos()/create_todo()/update_todo()/delete_todo()/health() MUST call internal request with a PLAIN STRING LITERAL first argument — request('list_todos',{params:{},body:null}), request('health',{params:{},body:null}), request('create_todo',{params:{},body:{title}}), request('update_todo',{params:{id:String(nid)},body:{done}}), request('delete_todo',{params:{id:String(nid)},body:null}) — never an endpoint/ROUTES/object (fixes 'Unknown route_id: [object Object]'). Internal request(routeId,opts) maps string route_id via verbatim endpoint table to method/path (encodeURIComponent(String(params.id))), delegates to preExistingRequest/tk.request with string literal first arg, falls back to fetch on Unknown-route_id/[object Object] errors. api.request(routeId,opts) accepts only string route_id, never coerces objects. Endpoints verbatim from server_graph operations/todos: health GET /health, list_todos GET /api/todos, create_todo POST /api/todos {title:string}, update_todo PATCH /api/todos/:id {id:string,done:boolean}, delete_todo DELETE /api/todos/:id {id:string}; id is string via String(id) coercion and non-empty String(id).trim() !== ''. Registers tk.registerEndpoint/registerRoute/registerValidator. API base via tk.getApiBaseUrl()/TK_API_BASE_URL/__API_BASE_URL__/__TITANKRON_API_BASE__/localStorage default '' trimmed, no hardcoded localhost. Fetch fallback JSON headers, !ok throws status+message, normalization array/todos/data/rows + todo unwrap. Preserves window.TodoBridge/window.tkBridge merging without overwriting fixed shared request with object-keyed one. Never touches pages/shared/*, never defines sh-* elements, never accesses .shadowRoot, never redefines --sh-* tokens. */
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
        if (!b) { try { b = window.localStorage ? (window.localStorage.getItem('tk_api_base_url') || window.localStorage.getItem('TK_API_BASE_URL') || '') : ''; } catch (e2) { b = ''; } }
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

  var ENDPOINT_TABLE = {
    health: { method: 'GET', path: '/health' },
    list_todos: { method: 'GET', path: '/api/todos' },
    create_todo: { method: 'POST', path: '/api/todos' },
    update_todo: { method: 'PATCH', path: '/api/todos/:id' },
    delete_todo: { method: 'DELETE', path: '/api/todos/:id' }
  };

  async function request(routeId, opts) {
    if (typeof routeId !== 'string' || !routeId) throw makeError('route_id must be a plain string literal.', 400, null);
    var o = opts || {};
    var params = o.params || {};
    var body = o.body !== undefined ? o.body : null;
    var ep = ENDPOINT_TABLE[routeId];
    if (!ep) throw makeError('Unknown route_id: ' + routeId, 400, null);
    var path = ep.path;
    if (path.indexOf(':id') !== -1) {
      if (params.id === undefined || params.id === null || params.id === '') throw makeError('Todo id is required.', 400, null);
      path = path.replace(':id', encodeURIComponent(String(params.id)));
    }
    if (preExistingRequest) {
      try {
        var result = await preExistingRequest(routeId, { params: params, body: body });
        return unwrap(result);
      } catch (e) {
        if (e && e.status !== undefined && e.status !== null) throw e;
        var msg = e && e.message ? String(e.message) : '';
        if (msg.indexOf('Unknown route_id') === -1 && msg.indexOf('[object Object]') === -1) throw e;
      }
    } else {
      var t = getTk();
      if (t && typeof t.request === 'function') {
        try {
          var r2 = await t.request(routeId, { params: params, body: body });
          return unwrap(r2);
        } catch (e2) {
          if (e2 && e2.status !== undefined && e2.status !== null) throw e2;
          var msg2 = e2 && e2.message ? String(e2.message) : '';
          if (msg2.indexOf('Unknown route_id') === -1 && msg2.indexOf('[object Object]') === -1) throw e2;
        }
      }
    }
    return fetchRequest(routeId, ep.method, path, body);
  }

  function normalizeId(id) {
    if (id === undefined || id === null || String(id) === '') throw makeError('Todo id is required.', 400, null);
    if (String(id).trim() === '') throw makeError('Todo id is required.', 400, null);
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
    var data = await request('health', { params: {}, body: null });
    return data;
  }

  async function list_todos() {
    var data = await request('list_todos', { params: {}, body: null });
    if (Array.isArray(data)) return data;
    if (data && Array.isArray(data.todos)) return data.todos;
    if (data && Array.isArray(data.data)) return data.data;
    if (data && data.data && Array.isArray(data.data.todos)) return data.data.todos;
    if (data && Array.isArray(data.rows)) return data.rows;
    return [];
  }

  async function create_todo(titleOrObj) {
    var titleRaw = '';
    if (typeof titleOrObj === 'string') titleRaw = titleOrObj;
    else if (titleOrObj && typeof titleOrObj.title === 'string') titleRaw = titleOrObj.title;
    var title = titleRaw.trim();
    if (!title) throw makeError('Title is required.', 400, null);
    if (title.length > 100) throw makeError('Title must be 100 characters or fewer.', 400, null);
    var data = await request('create_todo', { params: {}, body: { title: title } });
    if (data && typeof data === 'object' && 'todo' in data && data.todo) return data.todo;
    return data;
  }

  async function update_todo(idOrObj, done) {
    var id = idOrObj;
    var doneVal = done;
    if (idOrObj && typeof idOrObj === 'object' && !Array.isArray(idOrObj)) {
      id = idOrObj.id;
      if (doneVal === undefined && typeof idOrObj.done === 'boolean') doneVal = idOrObj.done;
    }
    if (doneVal && typeof doneVal === 'object' && !Array.isArray(doneVal)) doneVal = doneVal.done;
    var nid = normalizeId(id);
    if (typeof doneVal !== 'boolean') throw makeError('done must be a boolean.', 400, null);
    var data = await request('update_todo', { params: { id: String(nid) }, body: { done: doneVal } });
    if (data && typeof data === 'object' && 'todo' in data && data.todo) return data.todo;
    return data;
  }

  async function delete_todo(idOrObj) {
    var id = idOrObj;
    if (idOrObj && typeof idOrObj === 'object' && !Array.isArray(idOrObj)) id = idOrObj.id;
    var nid = normalizeId(id);
    var data = await request('delete_todo', { params: { id: String(nid) }, body: null });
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
    request: function (routeId, opts) {
      if (typeof routeId !== 'string' || !routeId) throw makeError('route_id must be a plain string literal.', 400, null);
      return request(routeId, opts || { params: {}, body: null });
    },
    getApiBaseUrl: getApiBaseUrl
  };

  try {
    if (typeof tk !== 'undefined' && tk && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('health', '/health', { status: 'string' }, 'health', { method: 'GET' });
      tk.registerEndpoint('list_todos', '/api/todos', { todos: 'array' }, 'list_todos', { method: 'GET' });
      tk.registerEndpoint('create_todo', '/api/todos', { title: 'string' }, 'create_todo', { method: 'POST' });
      tk.registerEndpoint('update_todo', '/api/todos/:id', { id: 'string', done: 'boolean' }, 'update_todo', { method: 'PATCH' });
      tk.registerEndpoint('delete_todo', '/api/todos/:id', { id: 'string' }, 'delete_todo', { method: 'DELETE' });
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
          if (p.id === undefined || p.id === null || String(p.id).trim() === '' || typeof String(p.id) !== 'string') return { ok: false, error: 'id must be a non-empty string.' };
        }
        if (signal === 'delete_todo') {
          if (p.id === undefined || p.id === null || String(p.id).trim() === '' || typeof String(p.id) !== 'string') return { ok: false, error: 'id must be a non-empty string.' };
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
