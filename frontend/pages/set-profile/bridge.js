// pages/set-profile/bridge.js - Set Profile bridge (classic JS, tk in scope)
// Endpoints copied verbatim from routes.json backend_http_routes.

tk.registerEndpoint('profile-me', '/api/profile/me', {}, 'profile-me', { method: 'GET' });
tk.registerEndpoint('profile-save', '/api/profile/save', { age: 'any', first_name: 'string', last_name: 'string', nickname: 'string' }, 'profile-save', { method: 'POST' });

tk.registerRoute('request-profile-me', 'profile-me');
tk.registerRoute('request-profile-save', 'profile-save');

tk.registerValidator(function (payload, signal) {
  if (signal === 'request-profile-me') {
    if (!payload || typeof payload.token !== 'string' || payload.token.trim() === '') {
      return { ok: false, error: 'token is required' };
    }
    return { ok: true };
  }
  if (signal === 'request-profile-save') {
    if (!payload || typeof payload.token !== 'string' || payload.token.trim() === '') {
      return { ok: false, error: 'token is required' };
    }
    if (typeof payload.first_name !== 'string' || payload.first_name.trim() === '') {
      return { ok: false, error: 'first_name is required' };
    }
    if (typeof payload.last_name !== 'string' || payload.last_name.trim() === '') {
      return { ok: false, error: 'last_name is required' };
    }
    if (typeof payload.nickname !== 'string' || payload.nickname.trim() === '') {
      return { ok: false, error: 'nickname is required' };
    }
    var ageNum = Number(payload.age);
    if (!isFinite(ageNum) || Math.floor(ageNum) !== ageNum) {
      return { ok: false, error: 'age must be an integer' };
    }
    return { ok: true };
  }
  return { ok: true };
});

function bridgeStatusOf(res, fallback) {
  if (res && typeof res.status === 'number') return res.status;
  if (res && typeof res.statusCode === 'number') return res.statusCode;
  return fallback;
}

function bridgeOkOf(res, status) {
  if (res && typeof res.ok === 'boolean') return res.ok;
  return status >= 200 && status < 300;
}

function bridgeBodyOf(res) {
  if (res && res.body !== undefined) return res.body;
  return res || {};
}

async function bridgeInvoke(name, payload, token) {
  var opts = { headers: { Authorization: 'Bearer ' + token }, token: token };
  if (typeof tk.callEndpoint === 'function') {
    return await tk.callEndpoint(name, payload, opts);
  }
  if (typeof tk.request === 'function') {
    return await tk.request(name, payload, opts);
  }
  if (typeof tk.call === 'function') {
    return await tk.call(name, payload, opts);
  }
  throw new Error('No endpoint caller available');
}

tk.listen('request-profile-me', async function (payload) {
  var token = payload && typeof payload.token === 'string' ? payload.token : '';
  if (!token || token.trim() === '') {
    tk.emit('profile-me-response', { ok: false, status: 400, profile_completed: false, profile: null, error: 'token is required' });
    return;
  }
  try {
    var res = await bridgeInvoke('profile-me', { token: token }, token);
    var status = bridgeStatusOf(res, 200);
    var ok = bridgeOkOf(res, status);
    var body = bridgeBodyOf(res) || {};
    var profile = null;
    if (body && body.profile !== undefined) profile = body.profile;
    else if (res && res.profile !== undefined) profile = res.profile;
    else if (body && (body.first_name !== undefined || body.last_name !== undefined || body.nickname !== undefined || body.age !== undefined)) profile = body;
    var profileCompleted = false;
    if (body && typeof body.profile_completed === 'boolean') profileCompleted = body.profile_completed;
    else if (res && typeof res.profile_completed === 'boolean') profileCompleted = res.profile_completed;
    else if (profile && typeof profile.profile_completed === 'boolean') profileCompleted = profile.profile_completed;
    var error = null;
    if (body && body.error) error = body.error;
    else if (res && res.error) error = res.error;
    else if (!ok) error = 'Request failed';
    tk.emit('profile-me-response', { ok: ok, status: status, profile_completed: profileCompleted, profile: profile, error: error });
  } catch (err) {
    tk.emit('profile-me-response', { ok: false, status: 0, profile_completed: false, profile: null, error: err && err.message ? err.message : String(err) });
  }
});

tk.listen('request-profile-save', async function (payload) {
  var token = payload && typeof payload.token === 'string' ? payload.token : '';
  if (!token || token.trim() === '') {
    tk.emit('profile-save-response', { ok: false, status: 400, body: null, error: 'token is required' });
    return;
  }
  if (!payload || typeof payload.first_name !== 'string' || payload.first_name.trim() === '') {
    tk.emit('profile-save-response', { ok: false, status: 400, body: null, error: 'first_name is required' });
    return;
  }
  if (typeof payload.last_name !== 'string' || payload.last_name.trim() === '') {
    tk.emit('profile-save-response', { ok: false, status: 400, body: null, error: 'last_name is required' });
    return;
  }
  if (typeof payload.nickname !== 'string' || payload.nickname.trim() === '') {
    tk.emit('profile-save-response', { ok: false, status: 400, body: null, error: 'nickname is required' });
    return;
  }
  var ageNum = Number(payload.age);
  if (!isFinite(ageNum) || Math.floor(ageNum) !== ageNum) {
    tk.emit('profile-save-response', { ok: false, status: 400, body: null, error: 'age must be an integer' });
    return;
  }
  var bodyPayload = {
    first_name: payload.first_name,
    last_name: payload.last_name,
    age: parseInt(ageNum, 10),
    nickname: payload.nickname,
    token: token
  };
  try {
    var res = await bridgeInvoke('profile-save', bodyPayload, token);
    var status = bridgeStatusOf(res, 200);
    var ok = bridgeOkOf(res, status);
    var body = bridgeBodyOf(res);
    var error = null;
    if (body && typeof body === 'object' && body.error) error = body.error;
    else if (res && res.error) error = res.error;
    else if (!ok) error = 'Request failed';
    tk.emit('profile-save-response', { ok: ok, status: status, body: body, error: error });
    // profile-saved is primarily emitted by actions.js on save success; bridge only forwards the result above to avoid duplicate emission.
  } catch (err) {
    tk.emit('profile-save-response', { ok: false, status: 0, body: null, error: err && err.message ? err.message : String(err) });
  }
});
