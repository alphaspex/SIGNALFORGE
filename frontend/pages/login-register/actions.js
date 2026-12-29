(function () {
  var emailEl = document.getElementById('auth-email');
  var passwordEl = document.getElementById('auth-password');
  var loginBtn = document.getElementById('login-submit-btn');
  var registerBtn = document.getElementById('register-submit-btn');
  var errorEl = document.getElementById('auth-error');
  var shellEl = document.querySelector('sh-app-shell');
  var inFlight = false;

  function showError(message) {
    if (!errorEl) return;
    errorEl.setAttribute('kind', 'error');
    errorEl.removeAttribute('hidden');
    errorEl.hidden = false;
    errorEl.textContent = message;
  }

  function hideError() {
    if (!errorEl) return;
    errorEl.setAttribute('hidden', '');
    errorEl.hidden = true;
    errorEl.textContent = '';
  }

  function setButtonsDisabled(disabled) {
    if (loginBtn) loginBtn.disabled = disabled;
    if (registerBtn) registerBtn.disabled = disabled;
  }

  function readCredentials() {
    var email = emailEl ? String(emailEl.value || '').trim() : '';
    var password = passwordEl ? String(passwordEl.value || '') : '';
    return { email: email, password: password };
  }

  function validate(creds) {
    if (!creds.email) return 'Email is required.';
    if (!creds.password) return 'Password is required.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(creds.email)) return 'Please enter a valid email address.';
    return '';
  }

  function extractData(res) {
    if (!res || typeof res !== 'object') return null;
    if (res.results && res.results.length) {
      var first = res.results[0];
      if (first && first.data && typeof first.data === 'object') return first.data;
      if (first && first.outputs && typeof first.outputs === 'object') return first.outputs;
    }
    if (res.data && typeof res.data === 'object') return res.data;
    if (res.outputs && typeof res.outputs === 'object') return res.outputs;
    if (res.token !== undefined) return res;
    return null;
  }

  function extractErrorMessage(res, fallback) {
    if (res && typeof res === 'object') {
      if (res.results && res.results.length) {
        var first = res.results[0];
        var d = first && (first.data || first.error || first);
        if (d && typeof d === 'object') {
          if (d.message) return String(d.message);
          if (d.error) return String(d.error);
        }
        if (first && first.status && first.status !== 200 && first.status !== 'ok') {
          // fall through to fallback unless message found above
        }
      }
      if (res.message) return String(res.message);
      if (res.error) return String(res.error);
    }
    return fallback;
  }

  function isFailure(res, data) {
    if (!res || typeof res !== 'object') return true;
    if (res.ok === false) return true;
    if (res.results && res.results.length && res.results[0] && res.results[0].ok === false) return true;
    if (!data || data.token === undefined) return true;
    return false;
  }

  async function handleSubmit(kind) {
    if (inFlight) return;
    var creds = readCredentials();
    var validationError = validate(creds);
    if (validationError) {
      showError(validationError);
      return;
    }
    hideError();
    inFlight = true;
    setButtonsDisabled(true);
    try {
      var payload = { email: creds.email, password: creds.password };
      var signalName = kind === 'login' ? 'login_submit' : 'register_submit';
      var endpoint = kind === 'login' ? 'auth_login' : 'auth_register';
      await tk.emit(signalName, payload);
      var res = await tk.emit(endpoint, payload);
      var data = extractData(res);
      if (isFailure(res, data)) {
        showError(extractErrorMessage(res, kind === 'login' ? 'Login failed. Please try again.' : 'Registration failed. Please try again.'));
        return;
      }
      var token = data.token;
      var userId = data.user_id;
      var userEmail = data.email;
      var profileFilled = data.profile_filled;
      tk.setState('auth_token', token);
      tk.setState('user_id', userId);
      tk.setState('user_email', userEmail);
      tk.setState('profile_filled', profileFilled);
      hideError();
      var detail = { auth_token: token, user_email: userEmail, user_id: userId, profile_filled: profileFilled };
      if (shellEl) {
        shellEl.dispatchEvent(new CustomEvent('sh-auth-changed', { detail: detail, bubbles: true, composed: true }));
      }
      if (profileFilled === true) {
        tk.navigate('home');
      } else {
        tk.navigate('set-profile');
      }
    } catch (err) {
      showError(err && err.message ? String(err.message) : 'Something went wrong. Please try again.');
    } finally {
      inFlight = false;
      setButtonsDisabled(false);
    }
  }

  if (loginBtn) {
    loginBtn.addEventListener('click', function () { handleSubmit('login'); });
  }
  if (registerBtn) {
    registerBtn.addEventListener('click', function () { handleSubmit('register'); });
  }
})();
