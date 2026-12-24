(function () {
  'use strict';
  var tk = window.tk || {};
  function getTk() { return window.tk || tk; }
  try {
    if (window.tk && typeof window.tk.registerRoute === 'function') {
      window.tk.registerRoute('health', {method:'GET', path:'/health'});
      window.tk.registerRoute('register', {method:'POST', path:'/api/auth/register'});
      window.tk.registerRoute('login', {method:'POST', path:'/api/auth/login'});
      window.tk.registerRoute('get_me', {method:'GET', path:'/api/me'});
    }
  } catch (e) {}
  try {
    if (window.tk && typeof window.tk.registerEndpoint === 'function') {
      window.tk.registerEndpoint('health', '/health', {inputs:{}, outputs:{status:'string', error:'string?'}}, 'health', {method:'GET'});
      window.tk.registerEndpoint('register', '/api/auth/register', {inputs:{name:'string?', email:'string?', password:'string?'}, outputs:{id:'int', name:'string', email:'string', role:'string', token:'string', error:'string?'}}, 'register', {method:'POST'});
      window.tk.registerEndpoint('login', '/api/auth/login', {inputs:{email:'string?', password:'string?'}, outputs:{id:'int', name:'string', email:'string', role:'string', token:'string', error:'string?'}}, 'login', {method:'POST'});
      window.tk.registerEndpoint('get_me', '/api/me', {inputs:{authorization:'string?', token:'string?'}, outputs:{id:'int', name:'string', email:'string', role:'string', error:'string?'}}, 'get_me', {method:'GET'});
    }
  } catch (e) {}
  try {
    if (window.tk && typeof window.tk.registerValidator === 'function') {
      window.tk.registerValidator(function (payload, signal) {
        if (signal === 'register') {
          if (!payload || !payload.name || !payload.email || !payload.password) return {ok:false, error:'name, email and password are required'};
        }
        if (signal === 'login') {
          if (!payload || !payload.email || !payload.password) return {ok:false, error:'email and password are required'};
        }
        return {ok:true};
      });
    }
  } catch (e) {}
  async function doFetch(path, method, body) {
    var currentTk = getTk();
    if (currentTk && typeof currentTk.apiFetch === 'function') {
      var opts = {method: method};
      if (body !== undefined && body !== null && method !== 'GET') opts.body = body;
      return currentTk.apiFetch(path, opts);
    }
    var base = '';
    if (currentTk && typeof currentTk.getApiBaseUrl === 'function') base = currentTk.getApiBaseUrl() || '';
    var headers = {'Content-Type': 'application/json'};
    try {
      var token = null;
      if (currentTk && typeof currentTk.getState === 'function') token = currentTk.getState('auth_token');
      if (!token) token = localStorage.getItem('tk_auth_token');
      if (token) headers['Authorization'] = 'Bearer ' + token;
    } catch (e) {}
    var fetchOpts = {method: method, headers: headers};
    if (body !== undefined && body !== null && method !== 'GET') fetchOpts.body = JSON.stringify(body);
    var res = await fetch(base + path, fetchOpts);
    var text = '';
    try { text = await res.text(); } catch (e) {}
    var data = null;
    if (text) { try { data = JSON.parse(text); } catch (e) { data = text; } }
    if (!res.ok) {
      var err = new Error((data && data.error) || (data && data.message) || ('Request failed: ' + res.status));
      err.status = res.status;
      err.statusCode = res.status;
      err.data = data;
      throw err;
    }
    return data;
  }
  var bridge = {
    health: function () { return bridge.request('health', {params:{}, body:{}}); },
    register: function (input) { var b = input || {}; return bridge.request('register', {params:{}, body:{name:b.name, email:b.email, password:b.password}}); },
    login: function (input) { var b = input || {}; return bridge.request('login', {params:{}, body:{email:b.email, password:b.password}}); },
    get_me: function () { return bridge.request('get_me', {params:{}, body:{}}); },
    request: function (route_id, options) {
      var opts = options || {};
      var body = opts.body || {};
      var path = null;
      var method = 'GET';
      if (route_id === 'health') { path = '/health'; method = 'GET'; }
      else if (route_id === 'register') { path = '/api/auth/register'; method = 'POST'; }
      else if (route_id === 'login') { path = '/api/auth/login'; method = 'POST'; }
      else if (route_id === 'get_me') { path = '/api/me'; method = 'GET'; }
      else { var err = new Error('Unknown route_id: ' + route_id); err.status = 404; throw err; }
      return doFetch(path, method, body);
    }
  };
  window.AuthBridge = bridge;
  window.tkBridge = window.tkBridge || bridge;
  window.TkBridge = window.TkBridge || bridge;
})();
