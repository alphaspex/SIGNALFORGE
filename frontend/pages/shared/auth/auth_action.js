// >>> initAuth
function initAuth(ctx) { return (
(ctx) => {
  const LOGIN = 'auth_login';
  const SIGNUP = 'auth_signup';
  const GOOGLE = 'auth_google';
  const FORGOT = 'auth_forgot_password';
  const ME = 'auth_me';
  const LOGOUT = 'auth_logout';

  const roleSelect = ctx.shapeQuery('auth', 'getRoleSelect');
  const loginForm = ctx.shapeQuery('auth', 'getLoginForm');
  const signupForm = ctx.shapeQuery('auth', 'getSignupForm');
  const googleButton = ctx.shapeQuery('auth', 'getGoogleButton');
  const forgotForm = ctx.shapeQuery('auth', 'getForgotPasswordForm');

  const showMessage = (text, type = 'info') => {
    ctx.shapeQuery('auth', 'injectAuthMessage', { text, type });
  };

  const clearMessage = () => {
    ctx.shapeQuery('auth', 'injectAuthMessage', { text: '', type: 'info' });
  };

  const setLoading = (form, isLoading) => {
    const btn = form.querySelector('button[type="submit"]');
    if (btn) {
      btn.disabled = isLoading;
      btn.textContent = isLoading ? 'Loading...' : btn.dataset.originalText || btn.textContent;
      if (!isLoading && !btn.dataset.originalText) btn.dataset.originalText = btn.textContent;
    }
  };

  const getFormData = (form) => {
    const data = {};
    new FormData(form).forEach((value, key) => { data[key] = value; });
    return data;
  };

  const handleAuthResponse = async (result, onSuccess) => {
    if (result.ok) {
      clearMessage();
      await onSuccess(result.data);
    } else {
      showMessage(result.error || 'Authentication failed', 'error');
    }
  };

  const routeByRole = async (role) => {
    if (role === 'customer') {
      window.location.href = '/dashboard';
    } else if (role === 'provider') {
      window.location.href = '/provider_profile';
    } else {
      showMessage('Unknown role assigned', 'error');
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    clearMessage();
    setLoading(loginForm, true);
    try {
      const payload = getFormData(loginForm);
      const result = await ctx.emit(LOGIN, payload);
      await handleAuthResponse(result, async (data) => {
        await ctx.emit('AUTH_STATE_CHANGED', { authenticated: true, user: data.user, role: data.role });
        await routeByRole(data.role);
      });
    } catch (err) {
      showMessage(err.message || 'Login error', 'error');
    } finally {
      setLoading(loginForm, false);
    }
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    clearMessage();
    setLoading(signupForm, true);
    try {
      const payload = getFormData(signupForm);
      if (!payload.password || payload.password.length < 8) {
        showMessage('Password must be at least 8 characters', 'error');
        return;
      }
      if (payload.password !== payload.confirm_password) {
        showMessage('Passwords do not match', 'error');
        return;
      }
      const result = await ctx.emit(SIGNUP, payload);
      await handleAuthResponse(result, async (data) => {
        await ctx.emit('AUTH_STATE_CHANGED', { authenticated: true, user: data.user, role: data.role });
        await routeByRole(data.role);
      });
    } catch (err) {
      showMessage(err.message || 'Signup error', 'error');
    } finally {
      setLoading(signupForm, false);
    }
  };

  const handleGoogle = async () => {
    clearMessage();
    setLoading(googleButton, true);
    try {
      const result = await ctx.emit(GOOGLE, {});
      await handleAuthResponse(result, async (data) => {
        await ctx.emit('AUTH_STATE_CHANGED', { authenticated: true, user: data.user, role: data.role });
        await routeByRole(data.role);
      });
    } catch (err) {
      showMessage(err.message || 'Google sign-in failed', 'error');
    } finally {
      setLoading(googleButton, false);
    }
  };

  const handleForgotPassword = async (e) => {
    e.preventDefault();
    clearMessage();
    setLoading(forgotForm, true);
    try {
      const payload = getFormData(forgotForm);
      if (!payload.email) {
        showMessage('Please enter your email', 'error');
        return;
      }
      const result = await ctx.emit(FORGOT, payload);
      if (result.ok) {
        showMessage('Password reset link sent', 'success');
        forgotForm.reset();
      } else {
        showMessage(result.error || 'Forgot password failed', 'error');
      }
    } catch (err) {
      showMessage(err.message || 'Forgot password error', 'error');
    } finally {
      setLoading(forgotForm, false);
    }
  };

  const checkSession = async () => {
    try {
      const result = await ctx.emit(ME, {});
      if (result.ok && result.data && result.data.authenticated) {
        await ctx.emit('AUTH_STATE_CHANGED', { authenticated: true, user: result.data.user, role: result.data.role });
        await routeByRole(result.data.role);
      }
    } catch (err) {
      // Session check failed silently; user remains unauthenticated
    }
  };

  const handleLogout = async () => {
    try {
      const result = await ctx.emit(LOGOUT, {});
      if (result.ok) {
        await ctx.emit('AUTH_STATE_CHANGED', { authenticated: false, user: null, role: null });
        window.location.href = '/login';
      } else {
        showMessage(result.error || 'Logout failed', 'error');
      }
    } catch (err) {
      showMessage(err.message || 'Logout error', 'error');
    }
  };

  if (loginForm) loginForm.addEventListener('submit', handleLogin);
  if (signupForm) signupForm.addEventListener('submit', handleSignup);
  if (googleButton) googleButton.addEventListener('click', handleGoogle);
  if (forgotForm) forgotForm.addEventListener('submit', handleForgotPassword);

  checkSession();

  return {
    logout: handleLogout,
    checkSession
  };
}
)(ctx); }
// <<< initAuth

// >>> wireAuthLogout
function wireAuthLogout(ctx) { return (
(ctx) => {
  const logoutBtn = document.getElementById('auth-logout-button');
  if (!logoutBtn) return () => {};

  const handleLogout = async () => {
    try {
      const result = await ctx.emit('AUTH_LOGOUT', {});
      if (result.ok) {
        await ctx.emit('AUTH_STATE_CHANGED', { authenticated: false, user: null, role: null });
        window.location.href = '/login';
      }
    } catch (err) {
      console.error('Logout error', err);
    }
  };

  logoutBtn.addEventListener('click', handleLogout);
  return () => logoutBtn.removeEventListener('click', handleLogout);
}
)(ctx); }
// <<< wireAuthLogout

// >>> handleAuthStateChange
function handleAuthStateChange(ctx) { return (
(ctx) => {
  let unsubscribe = null;

  const applyAuthUI = (authenticated, role) => {
    const container = document.getElementById('auth-component');
    const dashboardLink = document.getElementById('nav-dashboard');
    const providerLink = document.getElementById('nav-provider-profile');
    const loginLink = document.getElementById('nav-login');
    const logoutLink = document.getElementById('nav-logout');

    if (container) {
      container.style.display = authenticated ? 'none' : 'block';
    }
    if (dashboardLink) dashboardLink.style.display = (authenticated && role === 'customer') ? 'block' : 'none';
    if (providerLink) providerLink.style.display = (authenticated && role === 'provider') ? 'block' : 'none';
    if (loginLink) loginLink.style.display = authenticated ? 'none' : 'block';
    if (logoutLink) logoutLink.style.display = authenticated ? 'block' : 'none';
  };

  const handler = (payload) => {
    applyAuthUI(!!payload.authenticated, payload.role || '');
  };

  ctx.on('AUTH_STATE_CHANGED', 'auth-component', handler);

  unsubscribe = () => {
    ctx.off('AUTH_STATE_CHANGED', 'auth-component', handler);
  };

  return unsubscribe;
}
)(ctx); }
// <<< handleAuthStateChange

// >>> validateAuthForms
function validateAuthForms(ctx) { return (
(ctx) => {
  const loginForm = ctx.shapeQuery('auth', 'getLoginForm');
  const signupForm = ctx.shapeQuery('auth', 'getSignupForm');
  const forgotForm = ctx.shapeQuery('auth', 'getForgotPasswordForm');

  const validateEmail = (email) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);

  const showFieldError = (input, message) => {
    input.setCustomValidity(message);
    input.reportValidity();
  };

  const clearFieldError = (input) => {
    input.setCustomValidity('');
  };

  if (loginForm) {
    const emailInput = loginForm.querySelector('input[name="email"]');
    const passwordInput = loginForm.querySelector('input[name="password"]');
    if (emailInput) {
      emailInput.addEventListener('blur', () => {
        if (emailInput.value && !validateEmail(emailInput.value)) showFieldError(emailInput, 'Invalid email');
        else clearFieldError(emailInput);
      });
    }
    if (passwordInput) {
      passwordInput.addEventListener('blur', () => {
        if (passwordInput.value && passwordInput.value.length < 8) showFieldError(passwordInput, 'Password too short');
        else clearFieldError(passwordInput);
      });
    }
  }

  if (signupForm) {
    const emailInput = signupForm.querySelector('input[name="email"]');
    const passwordInput = signupForm.querySelector('input[name="password"]');
    const confirmInput = signupForm.querySelector('input[name="confirm_password"]');
    const roleSelect = ctx.shapeQuery('auth', 'getRoleSelect');

    if (emailInput) {
      emailInput.addEventListener('blur', () => {
        if (emailInput.value && !validateEmail(emailInput.value)) showFieldError(emailInput, 'Invalid email');
        else clearFieldError(emailInput);
      });
    }
    if (passwordInput) {
      passwordInput.addEventListener('blur', () => {
        if (passwordInput.value && passwordInput.value.length < 8) showFieldError(passwordInput, 'Password must be at least 8 characters');
        else clearFieldError(passwordInput);
      });
    }
    if (confirmInput && passwordInput) {
      confirmInput.addEventListener('blur', () => {
        if (confirmInput.value && confirmInput.value !== passwordInput.value) showFieldError(confirmInput, 'Passwords do not match');
        else clearFieldError(confirmInput);
      });
    }
    if (roleSelect) {
      roleSelect.addEventListener('change', () => {
        if (!roleSelect.value) showFieldError(roleSelect, 'Please select a role');
        else clearFieldError(roleSelect);
      });
    }
  }

  if (forgotForm) {
    const emailInput = forgotForm.querySelector('input[name="email"]');
    if (emailInput) {
      emailInput.addEventListener('blur', () => {
        if (emailInput.value && !validateEmail(emailInput.value)) showFieldError(emailInput, 'Invalid email');
        else clearFieldError(emailInput);
      });
    }
  }

  return () => {};
}
)(ctx); }
// <<< validateAuthForms

// >>> toggleAuthForms
function toggleAuthForms(ctx) { return (
(ctx) => {
  const roleSelect = ctx.shapeQuery('auth', 'getRoleSelect');
  const loginForm = ctx.shapeQuery('auth', 'getLoginForm');
  const signupForm = ctx.shapeQuery('auth', 'getSignupForm');

  if (!roleSelect || !loginForm || !signupForm) return () => {};

  const updateVisibility = () => {
    const role = roleSelect.value;
    if (role === 'signup') {
      loginForm.style.display = 'none';
      signupForm.style.display = 'block';
    } else {
      loginForm.style.display = 'block';
      signupForm.style.display = 'none';
    }
  };

  roleSelect.addEventListener('change', updateVisibility);
  updateVisibility();

  return () => roleSelect.removeEventListener('change', updateVisibility);
}
)(ctx); }
// <<< toggleAuthForms

// >>> cleanupAuth
function cleanupAuth(ctx) { return (
(ctx) => {
  // Placeholder for any global auth cleanup if needed
  return () => {};
}
)(ctx); }
// <<< cleanupAuth
