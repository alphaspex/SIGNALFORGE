const loginForm = document.getElementById('loginForm');
const signupForm = document.getElementById('signupForm');
const tabLogin = document.getElementById('tabLogin');
const tabSignup = document.getElementById('tabSignup');
const loginError = document.getElementById('loginError');
const signupError = document.getElementById('signupError');
const toast = document.getElementById('toast');

function showError(el, msg) {
  if (!el) return;
  el.textContent = msg || '';
  el.style.display = msg ? 'block' : 'none';
}
function errMsg(res, fallback) {
  if (res && res.error) {
    if (typeof res.error === 'string') return res.error;
    return res.error.message || res.error.detail || fallback;
  }
  if (res && res.data && res.data.message) return res.data.message;
  return fallback;
}
function showTab(isLogin) {
  loginForm.style.display = isLogin ? 'block' : 'none';
  signupForm.style.display = isLogin ? 'none' : 'block';
  tabLogin.style.background = isLogin ? 'var(--sh-accent)' : 'var(--sh-surface-2)';
  tabSignup.style.background = isLogin ? 'var(--sh-surface-2)' : 'var(--sh-accent)';
  showError(loginError, '');
  showError(signupError, '');
}
function onSuccess(user) {
  const u = user || {};
  tk.setState('current_user', u);
  tk.emit('auth-changed', { user: u });
  tk.emit('toast-show', { message: 'Welcome' });
  if (toast) toast.textContent = 'Welcome';
  tk.navigate('board');
}
tabLogin.addEventListener('click', function () { showTab(true); });
tabSignup.addEventListener('click', function () { showTab(false); });

tk.on('navigate', function (e) {
  const to = (e && (e.page || e.to || (e.detail && (e.detail.page || e.detail.to)))) || '';
  if (to) tk.navigate(to);
});
tk.on('toast-show', function (e) {
  const msg = (e && (e.message || (e.detail && e.detail.message))) || '';
  if (toast && msg) toast.textContent = msg;
});

loginForm.addEventListener('submit', async function (ev) {
  ev.preventDefault();
  const email = document.getElementById('loginEmail').value.trim();
  const password = document.getElementById('loginPassword').value;
  if (!email || !password) { showError(loginError, 'Email and password are required.'); return; }
  if (email.indexOf('@') < 0) { showError(loginError, 'Enter a valid email.'); return; }
  showError(loginError, '');
  const res = await tk.call('auth_login', { email: email, password: password });
  if (res && res.ok) { onSuccess(res.data && res.data.user); }
  else { const m = errMsg(res, 'Login failed.'); showError(loginError, m); tk.emit('toast-show', { message: m }); }
});

signupForm.addEventListener('submit', async function (ev) {
  ev.preventDefault();
  const display_name = document.getElementById('signupName').value.trim();
  const email = document.getElementById('signupEmail').value.trim();
  const password = document.getElementById('signupPassword').value;
  if (!email || !password) { showError(signupError, 'Email and password are required.'); return; }
  if (email.indexOf('@') < 0) { showError(signupError, 'Enter a valid email.'); return; }
  if (password.length < 6) { showError(signupError, 'Password must be at least 6 characters.'); return; }
  showError(signupError, '');
  const payload = { email: email, password: password };
  if (display_name) payload.display_name = display_name;
  const res = await tk.call('auth_register', payload);
  if (res && res.ok) { onSuccess(res.data && res.data.user); }
  else { const m = errMsg(res, 'Signup failed.'); showError(signupError, m); tk.emit('toast-show', { message: m }); }
});

(async function () {
  const res = await tk.call('auth_me', {});
  if (res && res.ok && res.data && res.data.current_user) onSuccess(res.data.current_user);
})();
