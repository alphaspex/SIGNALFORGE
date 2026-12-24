(function () {
  'use strict';
  var WTK = window.tk || (typeof tk !== 'undefined' ? tk : null);
  function el(id) { return document.getElementById(id); }
  function getBridge() { return window.AuthBridge || window.tkBridge || window.TkBridge || null; }
  function toast(message, type) {
    var t = el('app-toast'); if (!t) return;
    t.setAttribute('message', message || '');
    t.setAttribute('type', type || 'success');
  }
  function live(message) { var n = el('auth-live'); if (n) n.textContent = message || ''; }
  function setText(id, txt) { var n = el(id); if (n) n.textContent = txt || ''; }
  function showPanel(user) {
    var p = el('current-user-panel'); if (!p || !user) return;
    setText('current-user-name', user.name || '');
    setText('current-user-email', user.email || '');
    setText('current-user-role', user.role || '');
    p.removeAttribute('hidden');
  }
  function hidePanel() { var p = el('current-user-panel'); if (p) p.setAttribute('hidden', ''); }
  function setLoading(on, btnId) {
    if (WTK && typeof WTK.setState === 'function') { try { WTK.setState('auth_loading', on); } catch (e) {} }
    var btn = btnId ? el(btnId) : null;
    if (btn) { if (on) btn.setAttribute('disabled', ''); else btn.removeAttribute('disabled'); }
    var sp = el('auth-loading');
    if (sp) { if (on) sp.removeAttribute('hidden'); else sp.setAttribute('hidden', ''); }
    if (on) { var es = el('auth-error-state'); if (es) es.setAttribute('hidden', ''); }
  }
  function extractError(err) {
    var status = err && (err.status || err.statusCode);
    var msg = (err && err.data && (err.data.error || err.data.message)) || (err && err.message) || '';
    if (!msg && status) msg = 'Request failed (' + status + ')';
    if (!msg) msg = 'Request failed';
    return { message: msg, status: status };
  }
  function showError(msg, formErrorId) {
    if (WTK && typeof WTK.setState === 'function') { try { WTK.setState('auth_error', msg); } catch (e) {} }
    var es = el('auth-error-state');
    if (es) { es.setAttribute('message', msg); es.removeAttribute('hidden'); }
    if (formErrorId) setText(formErrorId, msg);
    live(msg);
  }
  function clearErrors() {
    setText('register-error', ''); setText('login-error', ''); live('');
    var es = el('auth-error-state'); if (es) es.setAttribute('hidden', '');
    if (WTK && typeof WTK.setState === 'function') { try { WTK.setState('auth_error', null); } catch (e) {} }
  }
  async function callBridge(method, payload) {
    var bridge = getBridge();
    if (!bridge) throw new Error('Bridge unavailable');
    var name = payload && payload.name;
    var email = payload && payload.email;
    var password = payload && payload.password;
    if (method === 'register' && typeof bridge.register === 'function') return await bridge.register({name,email,password});
    if (method === 'login' && typeof bridge.login === 'function') return await bridge.login({email,password});
    if (method === 'get_me' && typeof bridge.get_me === 'function') return await bridge.get_me();
    if (method === 'health' && typeof bridge.health === 'function') return await bridge.health();
    if (typeof bridge.request !== 'function') throw new Error('Bridge unavailable');
    if (method === 'register') return await bridge.request('register',{params:{},body:{name,email,password}});
    if (method === 'login') return await bridge.request('login',{params:{},body:{email,password}});
    if (method === 'get_me') return await bridge.request('get_me',{params:{},body:{}});
    if (method === 'health') return await bridge.request('health',{params:{},body:{}});
    throw new Error('Unknown bridge method: ' + method);
  }
  async function runHealth() {
    var hs = el('health-status'); if (!hs) return;
    try { await callBridge('health', {}); hs.textContent = 'OK'; }
    catch (err) { hs.textContent = 'Offline: ' + extractError(err).message; }
  }
  function normalizeUser(data, fallback) {
    if (!data) return fallback || null;
    var u = data.user || data;
    return { id: u.id || (fallback && fallback.id), name: u.name || (fallback && fallback.name), email: u.email || (fallback && fallback.email), role: u.role || (fallback && fallback.role) };
  }
  async function handleAuthSuccess(data, successMsg) {
    var token = data && data.token;
    var user = normalizeUser(data, null);
    var hasUser = user && (user.name || user.email || user.id || user.role);
    if (token && !hasUser) {
      if (WTK && typeof WTK.setAuth === 'function') { try { WTK.setAuth(token, {}); } catch (e) {} }
      try { var me = await callBridge('get_me', {}); user = normalizeUser(me, user); } catch (e) {}
    } else if (!token && hasUser) {
      try { var me2 = await callBridge('get_me', {}); var u2 = normalizeUser(me2, user); if (u2 && (u2.name || u2.email)) user = u2; token = (me2 && me2.token) || token; } catch (e) {}
    }
    if (token && WTK && typeof WTK.setAuth === 'function') { try { WTK.setAuth(token, user || {}); } catch (e) {} }
    else if (WTK && typeof WTK.setState === 'function') {
      if (token) { try { WTK.setState('auth_token', token); } catch (e) {} }
      if (user) { try { WTK.setState('current_user', user); } catch (e) {} }
    }
    if (user) showPanel(user);
    toast(successMsg, 'success'); live(successMsg);
  }
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  function validateRegister(name, email, password) {
    if (!name) return 'Name is required.';
    if (!email) return 'Email is required.';
    if (!EMAIL_RE.test(email)) return 'Enter a valid email address.';
    if (!password || password.length < 6) return 'Password must be at least 6 characters.';
    return '';
  }
  function validateLogin(email, password) {
    if (!email) return 'Email is required.';
    if (!EMAIL_RE.test(email)) return 'Enter a valid email address.';
    if (!password || password.length < 6) return 'Password must be at least 6 characters.';
    return '';
  }
  async function refreshCurrentUser() {
    var token = null, user = null;
    if (WTK && typeof WTK.getState === 'function') { try { token = WTK.getState('auth_token'); user = WTK.getState('current_user'); } catch (e) {} }
    if (!token) { try { token = localStorage.getItem('tk_auth_token'); } catch (e) {} }
    if (!token || !user) return;
    showPanel(user);
    try {
      var me = await callBridge('get_me', {});
      var fresh = normalizeUser(me, user);
      if (fresh && (fresh.name || fresh.email || fresh.role)) {
        if (WTK && typeof WTK.setAuth === 'function') { try { WTK.setAuth(token, fresh); } catch (e) {} }
        showPanel(fresh);
      }
    } catch (err) {
      var info = extractError(err);
      if (info.status === 401 || info.status === 403) {
        if (WTK && typeof WTK.clearAuth === 'function') { try { WTK.clearAuth(); } catch (e) {} }
        hidePanel(); showError(info.message, null);
      } else { showError(info.message, null); }
    }
  }
  function init() {
    var apiInput = el('api-base-input');
    if (apiInput && WTK && typeof WTK.getApiBaseUrl === 'function') { try { apiInput.value = WTK.getApiBaseUrl() || ''; } catch (e) {} }
    else if (apiInput && WTK && typeof WTK.getState === 'function') { try { apiInput.value = WTK.getState('api_base_url') || ''; } catch (e) {} }
    runHealth();
    refreshCurrentUser();
    var saveBtn = el('api-base-save');
    if (saveBtn) saveBtn.addEventListener('click', function () {
      var v = apiInput ? apiInput.value : '';
      if (WTK && typeof WTK.setApiBaseUrl === 'function') { try { WTK.setApiBaseUrl(v); } catch (e) {} }
      else if (WTK && typeof WTK.setState === 'function') { try { WTK.setState('api_base_url', v); } catch (e) {} }
      toast('API URL saved', 'success'); live('API URL saved'); runHealth();
    });
    var regForm = el('register-form');
    if (regForm) regForm.addEventListener('submit', async function (ev) {
      ev.preventDefault(); clearErrors();
      var nameEl = el('register-name'), emailEl = el('register-email'), pwEl = el('register-password');
      var name = nameEl ? nameEl.value.trim() : '';
      var email = emailEl ? emailEl.value.trim() : '';
      var password = pwEl ? pwEl.value : '';
      var errMsg = validateRegister(name, email, password);
      if (errMsg) { setText('register-error', errMsg); live(errMsg); if (WTK && WTK.setState) { try { WTK.setState('auth_error', errMsg); } catch (e) {} } return; }
      setLoading(true, 'register-btn');
      try { var data = await callBridge('register', {name:name,email:email,password:password}); await handleAuthSuccess(data || {}, 'Registered successfully'); }
      catch (err) { showError(extractError(err).message, 'register-error'); }
      finally { setLoading(false, 'register-btn'); }
    });
    var loginForm = el('login-form');
    if (loginForm) loginForm.addEventListener('submit', async function (ev) {
      ev.preventDefault(); clearErrors();
      var emailEl = el('login-email'), pwEl = el('login-password');
      var email = emailEl ? emailEl.value.trim() : '';
      var password = pwEl ? pwEl.value : '';
      var errMsg = validateLogin(email, password);
      if (errMsg) { setText('login-error', errMsg); live(errMsg); if (WTK && WTK.setState) { try { WTK.setState('auth_error', errMsg); } catch (e) {} } return; }
      setLoading(true, 'login-btn');
      try { var data = await callBridge('login', {email:email,password:password}); await handleAuthSuccess(data || {}, 'Logged in successfully'); }
      catch (err) { showError(extractError(err).message, 'login-error'); }
      finally { setLoading(false, 'login-btn'); }
    });
    var logoutBtn = el('logout-btn');
    if (logoutBtn) logoutBtn.addEventListener('click', function () {
      if (WTK && typeof WTK.clearAuth === 'function') { try { WTK.clearAuth(); } catch (e) {} }
      else if (WTK && typeof WTK.logout === 'function') { try { WTK.logout(); } catch (e) {} }
      if (regForm) regForm.reset();
      if (loginForm) loginForm.reset();
      hidePanel(); clearErrors();
      toast('Logged out', 'success'); live('Logged out');
    });
    function onStateChanged() {
      if (!WTK || typeof WTK.getState !== 'function') return;
      var user = null, token = null;
      try { user = WTK.getState('current_user'); token = WTK.getState('auth_token'); } catch (e) { return; }
      if (token && user) showPanel(user); else if (!token && !user) hidePanel();
    }
    document.addEventListener('tk:state-changed', onStateChanged);
    document.addEventListener('auth_changed', onStateChanged);
    if (typeof tk !== 'undefined' && tk && typeof tk.on === 'function') { try { tk.on('auth_changed', onStateChanged); } catch (e) {} }
    if (WTK && typeof WTK.onState === 'function') { try { WTK.onState('current_user', onStateChanged); } catch (e) {} }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
