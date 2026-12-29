(function () {
  if (typeof tk === 'undefined') return;

  tk.registerEndpoint('auth_login', '/api/auth/login', { email: 'string', password: 'string' }, 'auth_login', { method: 'POST' });
  tk.registerEndpoint('auth_register', '/api/auth/register', { email: 'string', password: 'string' }, 'auth_register', { method: 'POST' });

  tk.registerRoute('login_submit', 'auth_login');
  tk.registerRoute('register_submit', 'auth_register');

  tk.registerValidator(function (payload, signal) {
    if (signal !== 'login_submit' && signal !== 'register_submit' && signal !== 'auth_login' && signal !== 'auth_register') {
      return { ok: true };
    }
    var data = payload || {};
    var email = typeof data.email === 'string' ? data.email.trim() : '';
    var password = typeof data.password === 'string' ? data.password : '';
    if (!email) {
      return { ok: false, message: 'Email is required.', error: 'Email is required.' };
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      return { ok: false, message: 'Please enter a valid email address.', error: 'Please enter a valid email address.' };
    }
    if (!password) {
      return { ok: false, message: 'Password is required.', error: 'Password is required.' };
    }
    return { ok: true };
  });
})();
