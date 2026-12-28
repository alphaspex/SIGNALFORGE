tk.registerEndpoint({route_id:'auth-register',method:'POST',url:'/api/auth/register'});
tk.registerEndpoint({route_id:'auth-login',method:'POST',url:'/api/auth/login'});
tk.registerRoute('auth-login-request','auth-login');
tk.registerRoute('auth-register-request','auth-register');

function normalizeAuthResponse(res) {
  if (!res || typeof res !== 'object') return { body: {}, statusCode: 0 };
  var body = res.body || res.data || res;
  if (body && typeof body === 'object' && body.data && typeof body.data === 'object' && !body.token && !body.auth_token && !body.authToken && !body.error && !body.message) {
    body = body.data;
  }
  var statusCode = res.statusCode || res.status || body.statusCode || body.status || 0;
  if (!statusCode && res.ok === true) statusCode = 200;
  return { body: body || {}, statusCode: statusCode };
}

function extractToken(body) {
  if (!body || typeof body !== 'object') return '';
  return body.token || body.auth_token || body.authToken || (body.data && (body.data.token || body.data.auth_token || body.data.authToken)) || '';
}

function extractError(body, statusCode) {
  if (body && typeof body === 'object') {
    if (body.error) return String(body.error);
    if (body.message) return String(body.message);
    if (body.data && body.data.error) return String(body.data.error);
    if (body.data && body.data.message) return String(body.data.message);
  }
  if (statusCode) return 'Request failed with status ' + statusCode;
  return 'Request failed';
}

function handleAuthSuccess(kind, email, res) {
  var normalized = normalizeAuthResponse(res);
  var body = normalized.body;
  var statusCode = normalized.statusCode;
  var token = extractToken(body);
  var isHttpOk = !statusCode || (statusCode >= 200 && statusCode < 300);
  if (!isHttpOk || !token) {
    var failureSignal = kind === 'login' ? 'auth-login-failure' : 'auth-register-failure';
    tk.emit(failureSignal, { error: extractError(body, statusCode) });
    return;
  }
  var profileCompleted = body.profile_completed === true || (body.data && body.data.profile_completed === true);
  tk.setState('auth_token', token);
  tk.setState('current_user_email', email);
  tk.setState('profile_completed', profileCompleted === true);
  try { localStorage.setItem('test_auth_token', token); } catch (e) {}
  tk.emit('auth-changed', { auth_token: token, current_user_email: email });
  var successSignal = kind === 'login' ? 'auth-login-success' : 'auth-register-success';
  tk.emit(successSignal, { auth_token: token, current_user_email: email, profile_completed: profileCompleted === true });
}

function handleAuthFailure(kind, err) {
  var failureSignal = kind === 'login' ? 'auth-login-failure' : 'auth-register-failure';
  var normalized = normalizeAuthResponse(err);
  var errorString = extractError(normalized.body, normalized.statusCode);
  if (err && err.message && errorString === 'Request failed') errorString = String(err.message);
  tk.emit(failureSignal, { error: errorString });
}

function callAuthEndpoint(routeId, url, body, kind, email) {
  var attempts = [];
  if (typeof tk.callEndpoint === 'function') attempts.push(function () { return tk.callEndpoint(routeId, body); });
  if (typeof tk.request === 'function') attempts.push(function () { return tk.request(routeId, body); });
  if (typeof tk.callEndpoint === 'function') attempts.push(function () { return tk.callEndpoint(url, body); });
  if (typeof tk.request === 'function') attempts.push(function () { return tk.request(url, { method: 'POST', body: body }); });
  if (!attempts.length) { handleAuthFailure(kind, { body: { error: 'No endpoint caller available' } }); return; }
  var index = 0;
  function tryNext() {
    if (index >= attempts.length) { handleAuthFailure(kind, { body: { error: 'Request failed' } }); return; }
    var attempt = attempts[index++];
    var result;
    try { result = attempt(); } catch (e) { tryNext(); return; }
    if (result && typeof result.then === 'function') {
      result.then(function (res) {
        var normalized = normalizeAuthResponse(res);
        var statusCode = normalized.statusCode;
        if (statusCode === 404 && index < attempts.length) { tryNext(); return; }
        handleAuthSuccess(kind, email, res);
      }, function (err) {
        var normalized = normalizeAuthResponse(err);
        if (normalized.statusCode === 404 && index < attempts.length) { tryNext(); return; }
        if (err && normalized.statusCode && normalized.statusCode !== 404) { handleAuthFailure(kind, err); return; }
        if (index < attempts.length && (!err || !normalized.statusCode)) { tryNext(); return; }
        handleAuthFailure(kind, err);
      });
    } else {
      handleAuthSuccess(kind, email, result);
    }
  }
  tryNext();
}

function handleAuthRequest(kind, payload) {
  var failureSignal = kind === 'login' ? 'auth-login-failure' : 'auth-register-failure';
  var email = payload && payload.email ? String(payload.email) : '';
  var password = payload && payload.password ? String(payload.password) : '';
  if (!email || email.indexOf('@') === -1 || !password) {
    tk.emit(failureSignal, { error: 'Email must contain @ and password must be non-empty' });
    return;
  }
  var body = { email: payload.email, password: payload.password };
  if (kind === 'login') {
    callAuthEndpoint('auth-login', '/api/auth/login', body, kind, email);
  } else {
    callAuthEndpoint('auth-register', '/api/auth/register', body, kind, email);
  }
}

tk.listen('auth-login-request', function (payload) { handleAuthRequest('login', payload || {}); });
tk.listen('auth-register-request', function (payload) { handleAuthRequest('register', payload || {}); });
