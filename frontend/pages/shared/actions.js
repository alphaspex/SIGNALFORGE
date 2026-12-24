(function () {
  'use strict';

  var runtimeTk = null;
  try {
    if (typeof tk !== 'undefined' && tk) runtimeTk = tk;
  } catch (e) {}

  var existingWindowTk = null;
  try {
    if (typeof window !== 'undefined' && window.tk) existingWindowTk = window.tk;
  } catch (e) {}

  var host = existingWindowTk || runtimeTk || {};

  var defaults = {
    api_base_url: '',
    todos: [],
    todos_loading: false,
    todos_error: null
  };

  var state = {
    api_base_url: defaults.api_base_url,
    todos: defaults.todos,
    todos_loading: defaults.todos_loading,
    todos_error: defaults.todos_error
  };

  // Preserve any values already readable from an existing tk.getState.
  try {
    if (host && typeof host.getState === 'function') {
      ['api_base_url', 'todos', 'todos_loading', 'todos_error'].forEach(function (key) {
        try {
          var v = host.getState(key);
          if (typeof v !== 'undefined') state[key] = v;
        } catch (e) {}
      });
    }
  } catch (e) {}

  function dispatch(name, detail) {
    try {
      var evt = null;
      if (typeof CustomEvent !== 'undefined') {
        evt = new CustomEvent(name, { bubbles: true, composed: true, detail: detail });
      } else if (typeof document !== 'undefined' && document.createEvent) {
        evt = document.createEvent('CustomEvent');
        evt.initCustomEvent(name, true, true, detail);
      }
      if (!evt) return;
      if (typeof document !== 'undefined' && document && typeof document.dispatchEvent === 'function') {
        document.dispatchEvent(evt);
      } else if (typeof window !== 'undefined' && window && typeof window.dispatchEvent === 'function') {
        window.dispatchEvent(evt);
      }
    } catch (e) {}
  }

  function normalizeBaseUrl(value) {
    if (value == null) return '';
    return String(value).trim().replace(/\/+$/, '');
  }

  function readLocalStorageBaseUrl() {
    try {
      if (typeof localStorage !== 'undefined' && localStorage) {
        return localStorage.getItem('tk_api_base_url') || '';
      }
    } catch (e) {}
    try {
      if (typeof window !== 'undefined' && window.localStorage) {
        return window.localStorage.getItem('tk_api_base_url') || '';
      }
    } catch (e) {}
    return '';
  }

  function getState(key) {
    if (typeof key === 'undefined' || key === null) {
      var copy = {};
      Object.keys(state).forEach(function (k) { copy[k] = state[k]; });
      return copy;
    }
    return state[key];
  }

  function setState(key, value) {
    // Support setState({ key: value }) as a convenience, spec form is (key, value).
    if (key && typeof key === 'object' && !Array.isArray(key)) {
      Object.keys(key).forEach(function (k) { setState(k, key[k]); });
      return;
    }
    if (typeof key !== 'string' || !key) return;
    state[key] = value;

    var detail = { key: key, value: value };
    detail[key] = value;
    dispatch('tk:state-changed', detail);

    if (key === 'todos') {
      var d1 = { key: key, value: value, todos: value };
      dispatch('todos_changed', d1);
    } else if (key === 'todos_loading') {
      dispatch('todos_loading', { key: key, value: value, todos_loading: value });
    } else if (key === 'todos_error') {
      dispatch('todos_error', { key: key, value: value, todos_error: value });
    }
  }

  function getApiBaseUrl() {
    var resolved = '';
    try {
      if (typeof window !== 'undefined' && window) {
        resolved = window.TK_API_BASE_URL || window.__API_BASE_URL__ || window.API_BASE_URL || '';
      }
    } catch (e) {}
    if (!resolved) resolved = readLocalStorageBaseUrl();
    if (!resolved) resolved = state.api_base_url || '';
    // If an existing host getState was preserved and differs, prefer it when no global/localStorage value exists.
    if (!resolved && host && typeof host.getState === 'function' && host.getState !== getState) {
      try { resolved = host.getState('api_base_url') || ''; } catch (e) {}
    }
    return normalizeBaseUrl(resolved);
  }

  function setApiBaseUrl(url) {
    var normalized = normalizeBaseUrl(url);
    // Store in state (dispatches tk:state-changed via our setState when available).
    try {
      if (host && typeof host.setState === 'function' && host.setState !== setState) {
        state.api_base_url = normalized;
        host.setState('api_base_url', normalized);
      } else {
        setState('api_base_url', normalized);
      }
    } catch (e) {
      try { state.api_base_url = normalized; } catch (e2) {}
    }
    try {
      if (typeof localStorage !== 'undefined' && localStorage) {
        localStorage.setItem('tk_api_base_url', normalized);
      }
    } catch (e) {}
    try {
      if (typeof window !== 'undefined' && window.localStorage) {
        window.localStorage.setItem('tk_api_base_url', normalized);
      }
    } catch (e) {}
    return normalized;
  }

  async function apiFetch(path, options) {
    var opts = options || {};
    var p = path == null ? '' : String(path);
    var base = getApiBaseUrl();
    var url = base + (p && p.charAt(0) === '/' ? p : (p ? '/' + p : ''));

    var headers = {};
    try { headers['Content-Type'] = 'application/json'; } catch (e) {}
    if (opts.headers) {
      try {
        if (typeof Headers !== 'undefined' && opts.headers instanceof Headers) {
          opts.headers.forEach(function (v, k) { headers[k] = v; });
        } else if (Array.isArray(opts.headers)) {
          opts.headers.forEach(function (pair) { if (pair && pair.length >= 2) headers[pair[0]] = pair[1]; });
        } else if (typeof opts.headers === 'object') {
          Object.keys(opts.headers).forEach(function (k) { headers[k] = opts.headers[k]; });
        }
      } catch (e) {}
    }

    var fetchOpts = {};
    Object.keys(opts).forEach(function (k) { if (k !== 'headers' && k !== 'body') fetchOpts[k] = opts[k]; });
    fetchOpts.headers = headers;
    if (typeof opts.body !== 'undefined') {
      if (opts.body === null || typeof opts.body === 'string' || (typeof FormData !== 'undefined' && opts.body instanceof FormData) || (typeof Blob !== 'undefined' && opts.body instanceof Blob)) {
        fetchOpts.body = opts.body;
      } else {
        try { fetchOpts.body = JSON.stringify(opts.body); } catch (e) { fetchOpts.body = opts.body; }
      }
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
          try { data = await cloned.json(); } catch (e) {
            try { data = await cloned.text(); } catch (e2) { data = null; }
          }
        } else if (response && typeof response.json === 'function') {
          try { data = await response.json(); } catch (e) { data = null; }
        }
      } catch (e) {}
      if (data && typeof data === 'object') {
        message = data.message || data.error || data.detail || '';
      } else if (typeof data === 'string' && data) {
        message = data;
      }
      if (!message && response && response.statusText) message = response.statusText;
      if (!message) message = 'Request failed with status ' + status;
      var err = new Error(message);
      err.status = status;
      err.statusCode = status;
      err.data = data;
      err.response = response;
      throw err;
    }

    if (response.status === 204) return null;
    try {
      if (typeof response.json === 'function') return await response.json();
    } catch (e) { return null; }
    return null;
  }

  // Preserve existing tk members; only fill in missing ones.
  function assignIfMissing(name, fn) {
    try {
      if (!host || typeof host[name] === 'undefined') host[name] = fn;
    } catch (e) {}
  }

  assignIfMissing('getState', getState);
  assignIfMissing('setState', setState);
  assignIfMissing('getApiBaseUrl', getApiBaseUrl);
  assignIfMissing('setApiBaseUrl', setApiBaseUrl);
  assignIfMissing('apiFetch', apiFetch);

  // Expose internal state snapshot helper without overwriting existing.
  assignIfMissing('_state', state);
  assignIfMissing('state', state);

  try {
    if (typeof window !== 'undefined' && !window.tk) window.tk = host;
  } catch (e) {}
})();
