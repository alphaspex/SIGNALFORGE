(function () {
  'use strict';
  var tk = window.tk || null;

  function getBase() {
    try {
      if (window.tk && tk.getState) return (tk.getState('apiBaseUrl') || '').replace(/\/+$/, '');
    } catch (e) {}
    return '';
  }
  function getToken() {
    try {
      if (window.tk && tk.getState) return tk.getState('token') || null;
    } catch (e) {}
    return null;
  }
  function setState(key, value) {
    try {
      if (window.tk && tk.setState) tk.setState(key, value);
    } catch (e) {}
  }
  function dispatch(name, detail) {
    window.dispatchEvent(new CustomEvent(name, { detail: detail, bubbles: true }));
  }
  function friendly(status, body) {
    if (body && body.error) return body.error;
    if (status === 400) return 'Please check your details.';
    return 'Request failed. Please try again.';
  }
  async function parseBody(res) {
    try { return await res.json(); } catch (e) { return {}; }
  }
  async function request(path, options) {
    var res = await fetch(getBase() + path, options);
    var body = await parseBody(res);
    if (!res.ok) {
      var err = new Error((body && body.error) || ('HTTP ' + res.status));
      err.status = res.status;
      err.body = body;
      throw err;
    }
    return body;
  }

  if (tk && tk.registerEndpoint) {
    tk.registerEndpoint('auth_register', '/api/auth/register', { name: 'string', email: 'string', password: 'string' }, 'auth_register', { method: 'POST' });
    tk.registerEndpoint('auth_login', '/api/auth/login', { email: 'string', password: 'string' }, 'auth_login', { method: 'POST' });
    tk.registerEndpoint('auth_me', '/api/me', { Authorization: 'string' }, 'auth_me', { method: 'GET' });
  }
  if (tk && tk.registerRoute) {
    tk.registerRoute('auth:register-requested', 'auth_register');
    tk.registerRoute('auth:login-requested', 'auth_login');
    tk.registerRoute('auth:me-requested', 'auth_me');
    tk.registerRoute('auth:logout-requested', 'auth:logout-loaded');
  }
  if (tk && tk.registerValidator) {
    tk.registerValidator(function (payload, signal) {
      var d = (payload && payload.detail) || payload || {};
      if (signal === 'auth:register-requested') {
        if (!d.name || !d.email || !d.password) return { ok: false, error: 'Please check your details.' };
        if (String(d.password).length < 6) return { ok: false, error: 'Please check your details.' };
      }
      if (signal === 'auth:login-requested') {
        if (!d.email || !d.password) return { ok: false, error: 'Please check your details.' };
      }
      return { ok: true };
    });
  }

  window.addEventListener('auth:register-requested', async function (event) {
    var detail = (event.detail || {});
    try {
      var body = await request('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: detail.name, email: detail.email, password: detail.password })
      });
      dispatch('auth:register-loaded', { user: body, email: detail.email });
    } catch (err) {
      if (err && err.status) {
        dispatch('auth:register-error', { message: (err.body && err.body.error) || friendly(err.status, err.body), status: err.status });
      } else {
        dispatch('auth:register-error', { message: 'Network error. Please try again.', status: 0 });
      }
    }
  });

  window.addEventListener('auth:login-requested', async function (event) {
    var detail = (event.detail || {});
    try {
      var body = await request('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: detail.email, password: detail.password })
      });
      var token = body.token;
      var user = body.user;
      if (token) setState('token', token);
      if (user) setState('currentUser', user);
      dispatch('auth:login-loaded', { token: token, user: user });
    } catch (err) {
      if (err && err.status) {
        var message;
        if (err.body && err.body.error) message = err.body.error;
        else if (err.status === 401) message = 'Invalid email or password.';
        else if (err.status === 400) message = 'Please check your details.';
        else message = friendly(err.status, err.body);
        dispatch('auth:login-error', { message: message, status: err.status });
      } else {
        dispatch('auth:login-error', { message: 'Network error. Please try again.', status: 0 });
      }
    }
  });

  window.addEventListener('auth:me-requested', async function () {
    try {
      var token = getToken();
      var headers = {};
      if (token) headers['Authorization'] = 'Bearer ' + token;
      var body = await request('/api/me', { method: 'GET', headers: headers });
      dispatch('auth:me-loaded', { user: body });
    } catch (err) {
      if (err && err.status) {
        if (err.status === 401) {
          setState('token', null);
          setState('currentUser', null);
          dispatch('auth:me-error', { message: (err.body && err.body.error) || friendly(err.status, err.body), status: 401 });
        } else {
          dispatch('auth:me-error', { message: (err.body && err.body.error) || friendly(err.status, err.body), status: err.status });
        }
      } else {
        dispatch('auth:me-error', { message: 'Network error. Please try again.', status: 0 });
      }
    }
  });

  window.addEventListener('auth:logout-requested', function () {
    setState('token', null);
    setState('currentUser', null);
    dispatch('auth:logout-loaded', {});
  });
})();
