(function () {
  'use strict';

  var runtimeTk = null;
  try { if (typeof tk !== 'undefined' && tk) runtimeTk = tk; } catch (e) {}
  var existingWindowTk = null;
  try { if (typeof window !== 'undefined' && window.tk) existingWindowTk = window.tk; } catch (e) {}
  var host = existingWindowTk || runtimeTk || {};

  function lsGet(key) {
    try { if (typeof localStorage !== 'undefined' && localStorage) return localStorage.getItem(key); } catch (e) {}
    try { if (typeof window !== 'undefined' && window.localStorage) return window.localStorage.getItem(key); } catch (e) {}
    return null;
  }
  function lsSet(key, value) {
    try { if (typeof localStorage !== 'undefined' && localStorage) { if (value == null) localStorage.removeItem(key); else localStorage.setItem(key, String(value)); } } catch (e) {}
    try { if (typeof window !== 'undefined' && window.localStorage) { if (value == null) window.localStorage.removeItem(key); else window.localStorage.setItem(key, String(value)); } } catch (e) {}
  }
  function lsRemove(key) { lsSet(key, null); }

  var state = {
    api_base_url: '',
    auth_token: null,
    current_user: null,
    projects: [],
    projects_loading: false,
    projects_error: null,
    selected_project_id: null,
    tasks: [],
    tasks_loading: false,
    tasks_error: null,
    tasks_total: 0,
    tasks_page: 1,
    tasks_limit: 20,
    users: [],
    users_loading: false,
    users_error: null,
    auth_loading: false,
    auth_error: null,
    comments: [],
    comments_loading: false,
    comments_error: null,
    selected_task_id: null,
    todos: [],
    todos_loading: false,
    todos_error: null
  };

  try { var _t = lsGet('tk_auth_token'); if (_t) state.auth_token = _t; } catch (e) {}
  try { var _p = lsGet('tk_selected_project_id'); if (_p != null && _p !== '') state.selected_project_id = _p; } catch (e) {}
  try { var _b = lsGet('tk_api_base_url'); if (_b) state.api_base_url = _b; } catch (e) {}

  // Preserve values already readable from an existing tk.getState (except hydrated auth keys already set).
  try {
    if (host && typeof host.getState === 'function') {
      Object.keys(state).forEach(function (key) {
        try {
          var v = host.getState(key);
          if (typeof v !== 'undefined' && v !== null && v !== '') {
            // Don't overwrite hydrated token/project with empty-ish; non-empty preserved values win.
            if (key === 'auth_token' && state.auth_token && !v) return;
            state[key] = v;
          } else if (typeof v !== 'undefined' && key !== 'auth_token' && key !== 'selected_project_id' && key !== 'api_base_url') {
            // Preserve explicit false/0/[]/null for non-hydrated keys only if host had them set intentionally is ambiguous; keep defaults.
          }
        } catch (e) {}
      });
    }
  } catch (e) {}
  // Re-apply hydration if preserved value was empty
  try { if (!state.auth_token) { var _t2 = lsGet('tk_auth_token'); if (_t2) state.auth_token = _t2; } } catch (e) {}
  try { if (state.selected_project_id == null) { var _p2 = lsGet('tk_selected_project_id'); if (_p2 != null && _p2 !== '') state.selected_project_id = _p2; } } catch (e) {}

  function dispatch(name, detail) {
    try {
      var evt = null;
      if (typeof CustomEvent !== 'undefined') evt = new CustomEvent(name, { bubbles: true, composed: true, detail: detail });
      else if (typeof document !== 'undefined' && document.createEvent) { evt = document.createEvent('CustomEvent'); evt.initCustomEvent(name, true, true, detail); }
      if (!evt) return;
      if (typeof document !== 'undefined' && document && typeof document.dispatchEvent === 'function') document.dispatchEvent(evt);
      else if (typeof window !== 'undefined' && window && typeof window.dispatchEvent === 'function') window.dispatchEvent(evt);
    } catch (e) {}
  }

  function normalizeBaseUrl(value) {
    if (value == null) return '';
    return String(value).trim().replace(/\/+$/, '');
  }

  function getState(key) {
    if (typeof key === 'undefined' || key === null) {
      var copy = {};
      Object.keys(state).forEach(function (k) { copy[k] = state[k]; });
      return copy;
    }
    return state[key];
  }

  var SPECIFIC_EVENTS = {
    auth_token: 'auth_changed',
    current_user: 'auth_changed',
    auth_loading: 'auth_loading',
    auth_error: 'auth_error',
    projects: 'projects_changed',
    projects_loading: 'projects_loading',
    projects_error: 'projects_error',
    tasks: 'tasks_changed',
    tasks_loading: 'tasks_loading',
    tasks_error: 'tasks_error',
    users: 'users_changed',
    users_loading: 'users_loading',
    users_error: 'users_error',
    comments: 'comments_changed',
    comments_loading: 'comments_loading',
    comments_error: 'comments_error',
    todos: 'todos_changed',
    todos_loading: 'todos_loading',
    todos_error: 'todos_error'
  };

  function setState(key, value) {
    if (key && typeof key === 'object' && !Array.isArray(key)) {
      Object.keys(key).forEach(function (k) { setState(k, key[k]); });
      return;
    }
    if (typeof key !== 'string' || !key) return;
    state[key] = value;
    if (key === 'auth_token') { if (value) lsSet('tk_auth_token', value); else lsRemove('tk_auth_token'); }
    if (key === 'selected_project_id') { if (value != null && value !== '') lsSet('tk_selected_project_id', value); else lsRemove('tk_selected_project_id'); }
    if (key === 'api_base_url') { if (value != null && value !== '') lsSet('tk_api_base_url', value); else lsRemove('tk_api_base_url'); }
    var detail = { key: key, value: value };
    detail[key] = value;
    dispatch('tk:state-changed', detail);
    dispatch('tk:' + key, detail);
    var specific = SPECIFIC_EVENTS[key];
    if (specific) dispatch(specific, detail);
  }

  function getApiBaseUrl() {
    var resolved = '';
    try { if (typeof window !== 'undefined' && window) resolved = window.TK_API_BASE_URL || window.__API_BASE_URL__ || window.API_BASE_URL || ''; } catch (e) {}
    if (!resolved) resolved = lsGet('tk_api_base_url') || '';
    if (!resolved) resolved = state.api_base_url || '';
    return normalizeBaseUrl(resolved);
  }

  function setApiBaseUrl(url) {
    var normalized = normalizeBaseUrl(url);
    setState('api_base_url', normalized);
    lsSet('tk_api_base_url', normalized);
    return normalized;
  }

  function setAuth(token, user) {
    if (token) lsSet('tk_auth_token', token);
    setState('auth_token', token || null);
    if (typeof user !== 'undefined') setState('current_user', user || null);
    dispatch('auth_changed', { key: 'auth_token', value: token || null, auth_token: token || null, current_user: state.current_user });
  }

  function clearAuth() {
    lsRemove('tk_auth_token');
    lsRemove('tk_selected_project_id');
    setState('auth_token', null);
    setState('current_user', null);
    setState('selected_project_id', null);
    setState('tasks', []);
    setState('projects', []);
    setState('selected_task_id', null);
    setState('comments', []);
  }

  function redirectToAuth() {
    try {
      var path = (typeof window !== 'undefined' && window.location && window.location.pathname) || '';
      if (path.indexOf('/auth/') === -1 && typeof window !== 'undefined' && window.location) window.location.href = '../auth/auth.html';
    } catch (e) {}
  }

  function logout() { clearAuth(); redirectToAuth(); }

  function requireAuth() {
    var token = state.auth_token || lsGet('tk_auth_token');
    if (token && state.current_user) { if (!state.auth_token) state.auth_token = token; return true; }
    clearAuth();
    redirectToAuth();
    return false;
  }

  function isAdmin() { return !!(state.current_user && state.current_user.role === 'admin'); }

  async function apiFetch(path, options) {
    var opts = options || {};
    var p = path == null ? '' : String(path);
    var base = getApiBaseUrl();
    var url = base + (p && p.charAt(0) === '/' ? p : (p ? '/' + p : ''));
    var headers = {};
    try { headers['Content-Type'] = 'application/json'; } catch (e) {}
    if (opts.headers) {
      try {
        if (typeof Headers !== 'undefined' && opts.headers instanceof Headers) opts.headers.forEach(function (v, k) { headers[k] = v; });
        else if (Array.isArray(opts.headers)) opts.headers.forEach(function (pair) { if (pair && pair.length >= 2) headers[pair[0]] = pair[1]; });
        else if (typeof opts.headers === 'object') Object.keys(opts.headers).forEach(function (k) { headers[k] = opts.headers[k]; });
      } catch (e) {}
    }
    var token = state.auth_token || lsGet('tk_auth_token');
    if (token && !headers['Authorization'] && !headers['authorization']) headers['Authorization'] = 'Bearer ' + token;
    var fetchOpts = {};
    Object.keys(opts).forEach(function (k) { if (k !== 'headers' && k !== 'body') fetchOpts[k] = opts[k]; });
    fetchOpts.headers = headers;
    if (typeof opts.body !== 'undefined') {
      if (opts.body === null || typeof opts.body === 'string' || (typeof FormData !== 'undefined' && opts.body instanceof FormData) || (typeof Blob !== 'undefined' && opts.body instanceof Blob)) fetchOpts.body = opts.body;
      else { try { fetchOpts.body = JSON.stringify(opts.body); } catch (e) { fetchOpts.body = opts.body; } }
    }
    var fetchFn = null;
    try { if (typeof fetch !== 'undefined') fetchFn = fetch; } catch (e) {}
    if (!fetchFn && typeof window !== 'undefined' && window.fetch) fetchFn = window.fetch.bind(window);
    if (!fetchFn) throw new Error('fetch is not available');
    var response = await fetchFn(url, fetchOpts);
    if (!response || !response.ok) {
      var status = response ? response.status : 0;
      var message = '';
      var data = null;
      try {
        if (response && typeof response.clone === 'function') {
          var cloned = response.clone();
          try { data = await cloned.json(); } catch (e) { try { data = await cloned.text(); } catch (e2) { data = null; } }
        } else if (response && typeof response.json === 'function') { try { data = await response.json(); } catch (e) { data = null; } }
      } catch (e) {}
      if (data && typeof data === 'object') message = data.message || data.error || data.detail || '';
      else if (typeof data === 'string' && data) message = data;
      if (!message && response && response.statusText) message = response.statusText;
      if (!message) message = 'Request failed with status ' + status;
      if (status === 401) dispatch('tk:unauthorized', { status: 401, statusCode: 401, data: data, message: message });
      var err = new Error(message);
      err.status = status; err.statusCode = status; err.data = data; err.response = response;
      throw err;
    }
    if (response.status === 204) return null;
    try {
      if (typeof response.text === 'function') {
        var text = await response.text();
        if (!text) return null;
        try { return JSON.parse(text); } catch (e) { return text; }
      }
      if (typeof response.json === 'function') return await response.json();
    } catch (e) { return null; }
    return null;
  }

  // Listen for unauthorized: clear auth and redirect to auth (except on auth page).
  try {
    if (!host.__tkUnauthorizedListenerInstalled && typeof document !== 'undefined' && document && typeof document.addEventListener === 'function') {
      host.__tkUnauthorizedListenerInstalled = true;
      document.addEventListener('tk:unauthorized', function () { clearAuth(); redirectToAuth(); });
    }
  } catch (e) {}
  try {
    if (!host.__tkUnauthorizedWindowListenerInstalled && typeof window !== 'undefined' && window && typeof window.addEventListener === 'function') {
      host.__tkUnauthorizedWindowListenerInstalled = true;
      window.addEventListener('tk:unauthorized', function () { clearAuth(); redirectToAuth(); });
    }
  } catch (e) {}

  // Preserve existing members; overwrite only the ones this rebuild owns.
  function assign(name, value) { try { host[name] = value; } catch (e) {} }
  assign('getState', getState);
  assign('setState', setState);
  assign('getApiBaseUrl', getApiBaseUrl);
  assign('setApiBaseUrl', setApiBaseUrl);
  assign('apiFetch', apiFetch);
  assign('setAuth', setAuth);
  assign('clearAuth', clearAuth);
  assign('logout', logout);
  assign('requireAuth', requireAuth);
  assign('isAdmin', isAdmin);
  try { if (typeof host._state === 'undefined') host._state = state; } catch (e) {}
  try { if (typeof host.state === 'undefined') host.state = state; } catch (e) {}
  try { if (typeof window !== 'undefined' && !window.tk) window.tk = host; } catch (e) {}
  try { if (typeof window !== 'undefined') window.tk = host; } catch (e) {}
})();
