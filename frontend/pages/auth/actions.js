(function () {
  'use strict';

  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function getTk() {
    try {
      if (typeof tk !== 'undefined' && tk) return tk;
    } catch (e) {}
    try {
      if (typeof window !== 'undefined' && window.tk) return window.tk;
    } catch (e) {}
    return null;
  }

  function tkSetState(key, val) {
    try {
      var runtime = getTk();
      if (runtime && typeof runtime.setState === 'function') runtime.setState(key, val);
    } catch (e) {}
  }

  function tkGetState(key) {
    try {
      var runtime = getTk();
      if (runtime && typeof runtime.getState === 'function') return runtime.getState(key);
    } catch (e) {}
    return null;
  }

  function el(id) {
    return document.getElementById(id);
  }

  function showError(id, message) {
    var node = el(id);
    if (!node) return;
    try {
      var inner = null;
      try { inner = node.querySelector('[data-error-message]'); } catch (e) {}
      if (inner) inner.textContent = message || '';
      else node.textContent = message || '';
    } catch (e) {}
    try { node.hidden = !message; } catch (e) {}
    try {
      if (message) node.removeAttribute('hidden');
      else node.setAttribute('hidden', '');
    } catch (e) {}
  }

  function clearErrors() {
    showError('login-error', '');
    showError('register-error', '');
  }

  function setLoading(submitId, loading) {
    var submit = el(submitId);
    if (!submit) return;
    try { submit.disabled = !!loading; } catch (e) {}
    try {
      if (loading) submit.setAttribute('disabled', '');
      else submit.removeAttribute('disabled');
    } catch (e) {}
    var indicator = null;
    try { indicator = submit.querySelector('sh-loading'); } catch (e) {}
    if (!indicator) {
      try { indicator = submit.querySelector('.loading-indicator'); } catch (e) {}
    }
    if (indicator) {
      try { indicator.hidden = !loading; } catch (e) {}
      try {
        if (loading) indicator.removeAttribute('hidden');
        else indicator.setAttribute('hidden', '');
      } catch (e) {}
    }
  }

  function reEnableSubmits() {
    setLoading('login-submit', false);
    setLoading('register-submit', false);
  }

  function showToast(message, type) {
    var region = null;
    try { region = document.getElementById('toast-region'); } catch (e) {}
    if (!region) {
      try { region = document.querySelector('sh-toast-region'); } catch (e) {}
    }
    if (region) {
      var methods = ['showToast', 'toast', 'show', 'notify'];
      for (var i = 0; i < methods.length; i++) {
        if (typeof region[methods[i]] === 'function') {
          try { region[methods[i]](message, type); return; } catch (e) { break; }
        }
      }
    }
    try {
      window.dispatchEvent(new CustomEvent('sh-toast', {
        bubbles: true,
        detail: { message: message, type: type || 'success' }
      }));
    } catch (e) {}
  }

  function dispatchAuthChanged(user) {
    try {
      window.dispatchEvent(new CustomEvent('auth-changed', {
        bubbles: true,
        detail: { user: user }
      }));
    } catch (e) {}
  }

  function switchToLogin() {
    var tabLogin = el('tab-login');
    var tabRegister = el('tab-register');
    var panelLogin = el('panel-login');
    var panelRegister = el('panel-register');
    if (tabLogin) tabLogin.setAttribute('aria-selected', 'true');
    if (tabRegister) tabRegister.setAttribute('aria-selected', 'false');
    if (panelLogin) panelLogin.removeAttribute('hidden');
    if (panelRegister) panelRegister.setAttribute('hidden', '');
    clearErrors();
  }

  function switchToRegister() {
    var tabLogin = el('tab-login');
    var tabRegister = el('tab-register');
    var panelLogin = el('panel-login');
    var panelRegister = el('panel-register');
    if (tabLogin) tabLogin.setAttribute('aria-selected', 'false');
    if (tabRegister) tabRegister.setAttribute('aria-selected', 'true');
    if (panelLogin) panelLogin.setAttribute('hidden', '');
    if (panelRegister) panelRegister.removeAttribute('hidden');
    clearErrors();
  }

  function friendlyError(detail, isLogin) {
    if (detail && detail.message) return String(detail.message);
    var status = detail ? detail.status : undefined;
    if (status === 400 || status === 401) return 'Invalid email or password.';
    if (!status || status === 0) return 'Network error. Please try again.';
    if (isLogin) return 'Invalid email or password.';
    return 'Network error. Please try again.';
  }

  function clearAuthAndNotify() {
    tkSetState('token', null);
    tkSetState('currentUser', null);
    dispatchAuthChanged(null);
  }

  function removeLogoutParam() {
    try {
      var params = new URLSearchParams(window.location.search);
      if (params.has('logout')) {
        params.delete('logout');
        var query = params.toString();
        var url = window.location.pathname + (query ? '?' + query : '') + window.location.hash;
        window.history.replaceState({}, '', url);
      }
    } catch (e) {}
  }

  function handleLogout() {
    clearAuthAndNotify();
    removeLogoutParam();
    reEnableSubmits();
    showToast('Logged out.', 'success');
  }

  function onLoginLoaded(event) {
    var detail = (event && event.detail) || {};
    reEnableSubmits();
    if (detail.token !== undefined) tkSetState('token', detail.token);
    if (detail.user !== undefined) tkSetState('currentUser', detail.user);
    dispatchAuthChanged(detail.user || null);
    showToast('Welcome back', 'success');
    window.location.href = '../projects/projects.html';
  }

  function onRegisterLoaded(event) {
    var detail = (event && event.detail) || {};
    reEnableSubmits();
    showToast('Account created. Please log in.', 'success');
    switchToLogin();
    var loginEmail = el('login-email');
    var loginPassword = el('login-password');
    var registerPassword = el('register-password');
    if (loginEmail && detail.email) loginEmail.value = String(detail.email);
    if (registerPassword) registerPassword.value = '';
    if (loginPassword) {
      try { loginPassword.focus(); } catch (e) {}
    }
  }

  function onMeLoaded() {
    reEnableSubmits();
    window.location.href = '../projects/projects.html';
  }

  function onMeError(event) {
    var detail = (event && event.detail) || {};
    reEnableSubmits();
    if (detail.status === 401) {
      tkSetState('token', null);
      tkSetState('currentUser', null);
    }
  }

  function onLoginError(event) {
    var detail = (event && event.detail) || {};
    setLoading('login-submit', false);
    showError('login-error', friendlyError(detail, true));
  }

  function onRegisterError(event) {
    var detail = (event && event.detail) || {};
    setLoading('register-submit', false);
    showError('register-error', friendlyError(detail, false));
  }

  window.addEventListener('auth:login-loaded', onLoginLoaded);
  window.addEventListener('auth:register-loaded', onRegisterLoaded);
  window.addEventListener('auth:me-loaded', onMeLoaded);
  window.addEventListener('auth:me-error', onMeError);
  window.addEventListener('auth:login-error', onLoginError);
  window.addEventListener('auth:register-error', onRegisterError);
  window.addEventListener('sh-logout', handleLogout);
  document.addEventListener('sh-logout', handleLogout);

  function init() {
    var tabLogin = el('tab-login');
    var tabRegister = el('tab-register');
    var loginForm = el('login-form');
    var registerForm = el('register-form');

    if (tabLogin) tabLogin.addEventListener('click', switchToLogin);
    if (tabRegister) tabRegister.addEventListener('click', switchToRegister);

    if (loginForm) {
      loginForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var emailEl = el('login-email');
        var passwordEl = el('login-password');
        var email = emailEl ? String(emailEl.value || '').trim() : '';
        var password = passwordEl ? String(passwordEl.value || '') : '';
        if (!email) { showError('login-error', 'Please enter your email address.'); return; }
        if (!EMAIL_RE.test(email)) { showError('login-error', 'Please enter a valid email address.'); return; }
        if (!password) { showError('login-error', 'Please enter your password.'); return; }
        showError('login-error', '');
        setLoading('login-submit', true);
        window.dispatchEvent(new CustomEvent('auth:login-requested', {
          bubbles: true,
          detail: { email: email, password: password }
        }));
      });
    }

    if (registerForm) {
      registerForm.addEventListener('submit', function (event) {
        event.preventDefault();
        var nameEl = el('register-name');
        var emailEl = el('register-email');
        var passwordEl = el('register-password');
        var name = nameEl ? String(nameEl.value || '').trim() : '';
        var email = emailEl ? String(emailEl.value || '').trim() : '';
        var password = passwordEl ? String(passwordEl.value || '') : '';
        if (!name) { showError('register-error', 'Please enter your full name.'); return; }
        if (!email) { showError('register-error', 'Please enter your email address.'); return; }
        if (!EMAIL_RE.test(email)) { showError('register-error', 'Please enter a valid email address.'); return; }
        if (password.length < 6) { showError('register-error', 'Password must be at least 6 characters long.'); return; }
        showError('register-error', '');
        setLoading('register-submit', true);
        window.dispatchEvent(new CustomEvent('auth:register-requested', {
          bubbles: true,
          detail: { name: name, email: email, password: password }
        }));
      });
    }

    // Guarded light-DOM fallback (item 8): if <sh-button type="submit"> does not
    // natively trigger form submission, forward its click via requestSubmit().
    // Never dispatches auth:*-requested directly; the submit handler owns that.
    // A capture-phase submit timestamp prevents double-dispatch if the host
    // does natively submit. No shadowRoot access, no sh-* definitions.
    function wireSubmitFallback(submitId, form) {
      var host = el(submitId);
      if (!host || !form) return;
      var lastSubmitAt = 0;
      try {
        form.addEventListener('submit', function () { lastSubmitAt = Date.now(); }, true);
      } catch (e) {}
      host.addEventListener('click', function (event) {
        try {
          if (String(host.tagName || '').toLowerCase() !== 'sh-button') return;
          var target = event ? event.target : null;
          if (target !== host && !(target && host.contains && host.contains(target))) return;
          if (host.disabled || host.hasAttribute('disabled')) return;
          setTimeout(function () {
            if (Date.now() - lastSubmitAt < 500) return;
            try { form.requestSubmit(); } catch (e) {}
          }, 0);
        } catch (e) {}
      });
    }
    wireSubmitFallback('login-submit', loginForm);
    wireSubmitFallback('register-submit', registerForm);

    reEnableSubmits();

    var hasLogout = false;
    try {
      hasLogout = new URLSearchParams(window.location.search).has('logout');
    } catch (e) {}

    if (hasLogout) {
      handleLogout();
    } else if (tkGetState('token')) {
      window.dispatchEvent(new CustomEvent('auth:me-requested', {
        bubbles: true,
        detail: {}
      }));
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
