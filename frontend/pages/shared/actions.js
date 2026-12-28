// Shared actions: sync auth/profile state declared in pages_manifest.
// Allowed state keys ONLY: auth_token, current_user_email, profile_completed.
// Allowed events ONLY: auth-changed, profile-saved. Storage key ONLY: test_auth_token.
// No fetch, no routes, no direct navigation: PageAgents react to state via tk.onState and navigate themselves.

function tkSharedReadToken() {
  try {
    var value = null;
    if (typeof localStorage !== 'undefined' && localStorage) {
      value = localStorage.getItem('test_auth_token');
    }
    return value ? String(value) : null;
  } catch (e) {
    return null;
  }
}

function tkSharedPersistToken(token) {
  try {
    if (typeof localStorage === 'undefined' || !localStorage) return;
    if (token) {
      localStorage.setItem('test_auth_token', String(token));
    } else {
      localStorage.removeItem('test_auth_token');
    }
  } catch (e) {}
}

function tkSharedDetail(payload) {
  if (!payload || typeof payload !== 'object') return {};
  if (payload.detail && typeof payload.detail === 'object') return payload.detail;
  return payload;
}

function tkSharedHas(obj, key) {
  return obj && Object.prototype.hasOwnProperty.call(obj, key);
}

function tkSharedSync(payload, isProfileSaved) {
  var detail = tkSharedDetail(payload);
  var hasToken = tkSharedHas(detail, 'auth_token') || tkSharedHas(detail, 'token');
  var hasEmail = tkSharedHas(detail, 'current_user_email') || tkSharedHas(detail, 'email');
  var hasProfile = tkSharedHas(detail, 'profile_completed');

  if (!hasToken && !hasEmail && !hasProfile) {
    // No recognized fields: for profile-saved with an empty payload, treat as completed.
    if (isProfileSaved) {
      tk.setState('profile_completed', true);
    }
    return;
  }

  if (hasToken) {
    var rawToken = tkSharedHas(detail, 'auth_token') ? detail.auth_token : detail.token;
    var token = rawToken ? String(rawToken) : null;
    tk.setState('auth_token', token);
    tkSharedPersistToken(token);
    if (!token) {
      if (!hasEmail) tk.setState('current_user_email', null);
      if (!hasProfile) tk.setState('profile_completed', false);
    }
  }

  if (hasEmail) {
    var rawEmail = tkSharedHas(detail, 'current_user_email') ? detail.current_user_email : detail.email;
    tk.setState('current_user_email', rawEmail ? String(rawEmail) : null);
  }

  if (hasProfile) {
    tk.setState('profile_completed', detail.profile_completed === true);
  } else if (isProfileSaved && hasToken && detail.auth_token !== null && detail.token !== null) {
    // A profile-saved event carrying a session implies completion only if explicitly flagged above;
    // otherwise leave profile_completed unchanged.
  }
}

// Init: read persisted token, default the other declared keys.
(function tkSharedInit() {
  var token = tkSharedReadToken();
  tk.setState('auth_token', token);
  tk.setState('current_user_email', null);
  tk.setState('profile_completed', false);
})();

tk.on('auth-changed', function (payload) {
  tkSharedSync(payload, false);
});

tk.on('profile-saved', function (payload) {
  tkSharedSync(payload, true);
});

// Fallback for CustomEvents dispatched on document with the same declared names.
if (typeof document !== 'undefined' && document && typeof document.addEventListener === 'function') {
  document.addEventListener('auth-changed', function (event) {
    tkSharedSync(event && event.detail ? event.detail : event, false);
  });
  document.addEventListener('profile-saved', function (event) {
    tkSharedSync(event && event.detail ? event.detail : event, true);
  });
}
