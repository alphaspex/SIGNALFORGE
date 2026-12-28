(function () {
  function getEl(id) {
    return document.getElementById(id);
  }

  function setMessage(text) {
    var el = getEl('auth-message');
    if (el) {
      el.textContent = text || '';
    }
  }

  function readCredentials() {
    var emailEl = getEl('email');
    var passwordEl = getEl('password');
    var email = emailEl && typeof emailEl.value === 'string' ? emailEl.value.trim() : '';
    var password = passwordEl && typeof passwordEl.value === 'string' ? passwordEl.value.trim() : '';
    return { email: email, password: password };
  }

  function validate(credentials) {
    if (!credentials.email || !credentials.password) {
      setMessage('Please enter both email and password.');
      return false;
    }
    return true;
  }

  async function handleLogin() {
    var credentials = readCredentials();
    if (!validate(credentials)) {
      return;
    }
    setMessage('Please wait...');
    try {
      await tk.emit('auth-login-request', { email: credentials.email, password: credentials.password });
    } catch (err) {
      setMessage('Login failed. Please try again.');
    }
  }

  async function handleRegister() {
    var credentials = readCredentials();
    if (!validate(credentials)) {
      return;
    }
    setMessage('Please wait...');
    try {
      await tk.emit('auth-register-request', { email: credentials.email, password: credentials.password });
    } catch (err) {
      setMessage('Registration failed. Please try again.');
    }
  }

  function handleAuthSuccess(payload) {
    setMessage('');
    if (payload && typeof payload.profile_completed === 'boolean' && typeof tk.setState === 'function') {
      tk.setState('profile_completed', payload.profile_completed);
    }
    if (payload && payload.profile_completed === true) {
      tk.navigate('home');
    } else {
      tk.navigate('set-profile');
    }
  }

  function handleLoginFailure(payload) {
    var message = payload && (payload.error || payload.message);
    setMessage(message ? String(message) : 'Login failed. Please try again.');
  }

  function handleRegisterFailure(payload) {
    var message = payload && (payload.error || payload.message);
    setMessage(message ? String(message) : 'Registration failed. Please try again.');
  }

  function handleAuthChanged() {
    setMessage('');
  }

  var loginBtn = getEl('login-btn');
  if (loginBtn) {
    loginBtn.addEventListener('click', handleLogin);
  }

  var registerBtn = getEl('register-btn');
  if (registerBtn) {
    registerBtn.addEventListener('click', handleRegister);
  }

  if (typeof tk.on === 'function') {
    tk.on('auth-login-success', handleAuthSuccess);
    tk.on('auth-register-success', handleAuthSuccess);
    tk.on('auth-login-failure', handleLoginFailure);
    tk.on('auth-register-failure', handleRegisterFailure);
    tk.on('auth-changed', handleAuthChanged);
  } else if (typeof tk.listen === 'function') {
    tk.listen('auth-login-success', handleAuthSuccess);
    tk.listen('auth-register-success', handleAuthSuccess);
    tk.listen('auth-login-failure', handleLoginFailure);
    tk.listen('auth-register-failure', handleRegisterFailure);
    tk.listen('auth-changed', handleAuthChanged);
  }
})();
