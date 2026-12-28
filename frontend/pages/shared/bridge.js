// Shared bridge: sync auth/profile state only. No backend endpoints here.
(function () {
  var _syncing = false;

  function _getState(key) {
    try {
      if (tk && typeof tk.getState === 'function') return tk.getState(key);
    } catch (e) {}
    return null;
  }

  function _setState(key, value) {
    try {
      if (tk && typeof tk.setState === 'function') tk.setState(key, value);
    } catch (e) {}
  }

  function _storageGet() {
    try { return window.localStorage.getItem('test_auth_token'); } catch (e) { return null; }
  }
  function _storageSet(value) {
    try {
      if (value) window.localStorage.setItem('test_auth_token', value);
      else window.localStorage.removeItem('test_auth_token');
    } catch (e) {}
  }

  function getSharedState() {
    return {
      auth_token: _getState('auth_token') || null,
      current_user_email: _getState('current_user_email') || null,
      profile_completed: !!_getState('profile_completed')
    };
  }

  // Expose state getter for pages to guard routes.
  try { if (tk) tk.getSharedState = getSharedState; } catch (e) {}
  try { if (tk) tk.getAuthState = getSharedState; } catch (e) {}
  try { window.getSharedState = getSharedState; } catch (e) {}

  function _detailOf(eventOrPayload) {
    if (!eventOrPayload) return {};
    if (eventOrPayload.detail && typeof eventOrPayload.detail === 'object') return eventOrPayload.detail;
    return eventOrPayload;
  }

  function _emitViaTk(name, detail) {
    try {
      if (tk && typeof tk.emit === 'function') tk.emit(name, detail);
    } catch (e) {}
  }

  function _emitViaWindow(name, detail) {
    try { window.dispatchEvent(new CustomEvent(name, { detail: detail })); } catch (e) {}
  }

  function _handleAuthChanged(eventOrPayload, source) {
    if (_syncing) return;
    var detail = _detailOf(eventOrPayload) || {};
    var authToken = ('auth_token' in detail) ? (detail.auth_token || null) : (_getState('auth_token') || null);
    var email = ('current_user_email' in detail) ? (detail.current_user_email || null) : (_getState('current_user_email') || null);
    _syncing = true;
    try {
      _setState('auth_token', authToken);
      _setState('current_user_email', email);
      _storageSet(authToken);
      var out = { auth_token: authToken, current_user_email: email };
      if (source === 'window') _emitViaTk('auth-changed', out);
      else if (source === 'tk') _emitViaWindow('auth-changed', out);
      else { _emitViaTk('auth-changed', out); _emitViaWindow('auth-changed', out); }
    } finally { _syncing = false; }
  }

  function _handleProfileSaved(eventOrPayload, source) {
    if (_syncing) return;
    var detail = _detailOf(eventOrPayload) || {};
    var completed = ('profile_completed' in detail) ? !!detail.profile_completed : !!_getState('profile_completed');
    _syncing = true;
    try {
      _setState('profile_completed', completed);
      var out = { profile_completed: completed };
      if (source === 'window') _emitViaTk('profile-saved', out);
      else if (source === 'tk') _emitViaWindow('profile-saved', out);
      else { _emitViaTk('profile-saved', out); _emitViaWindow('profile-saved', out); }
    } finally { _syncing = false; }
  }

  // Restore persisted token on load.
  var _stored = _storageGet();
  if (_stored) _setState('auth_token', _stored);

  // Window / document listeners (pages may dispatch CustomEvent).
  try { window.addEventListener('auth-changed', function (e) { _handleAuthChanged(e, 'window'); }); } catch (e) {}
  try { window.addEventListener('profile-saved', function (e) { _handleProfileSaved(e, 'window'); }); } catch (e) {}
  try { document.addEventListener('auth-changed', function (e) { _handleAuthChanged(e, 'window'); }); } catch (e) {}
  try { document.addEventListener('profile-saved', function (e) { _handleProfileSaved(e, 'window'); }); } catch (e) {}

  // tk bus listeners (pages may emit via tk).
  try { if (tk && typeof tk.on === 'function') tk.on('auth-changed', function (p) { _handleAuthChanged(p, 'tk'); }); } catch (e) {}
  try { if (tk && typeof tk.on === 'function') tk.on('profile-saved', function (p) { _handleProfileSaved(p, 'tk'); }); } catch (e) {}
})();
