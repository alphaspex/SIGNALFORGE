const $ = (id) => document.getElementById(id);
const loginForm = $('login-form'), signupForm = $('signup-form');
const tabLogin = $('tab-login'), tabSignup = $('tab-signup');

function showTab(isLogin) {
  loginForm.style.display = isLogin ? '' : 'none';
  signupForm.style.display = isLogin ? 'none' : '';
  tabLogin.style.background = isLogin ? 'var(--sh-accent)' : 'var(--sh-surface-2)';
  tabLogin.style.color = isLogin ? 'var(--sh-accent-text)' : 'var(--sh-text)';
  tabSignup.style.background = isLogin ? 'var(--sh-surface-2)' : 'var(--sh-accent)';
  tabSignup.style.color = isLogin ? 'var(--sh-text)' : 'var(--sh-accent-text)';
}
tabLogin.addEventListener('click', () => showTab(true));
tabSignup.addEventListener('click', () => showTab(false));

function setErr(id, msg) {
  const el = $(id);
  if (!el) return;
  el.textContent = msg || '';
  el.style.display = msg ? '' : 'none';
}
function validEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); }
function errText(res, fallback) {
  const e = res && res.error;
  if (!e) return fallback;
  if (typeof e === 'string') return e;
  return e.message || e.detail || e.error || JSON.stringify(e);
}
function onSuccess(user, msg) {
  if (user) tk.setState('current_user', user);
  tk.emit('auth:changed', { user: user || null });
  tk.emit('user:loaded', { user: user || null });
  tk.emit('toast:show', { message: msg, kind: 'success' });
  tk.navigate('board');
}

loginForm.addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const email = $('login-email').value.trim();
  const password = $('login-password').value;
  setErr('login-error', ''); setErr('login-email-error', ''); setErr('login-password-error', '');
  let ok = true;
  if (!email) { setErr('login-email-error', 'Email is required.'); ok = false; }
  else if (!validEmail(email)) { setErr('login-email-error', 'Enter a valid email address.'); ok = false; }
  if (!password) { setErr('login-password-error', 'Password is required.'); ok = false; }
  else if (password.length < 6) { setErr('login-password-error', 'Password must be at least 6 characters.'); ok = false; }
  if (!ok) return;
  const res = await tk.call('login', { email: email, password: password });
  if (res && res.ok) { onSuccess(res.data && res.data.user, 'Logged in successfully.'); }
  else { const m = errText(res, 'Login failed.'); setErr('login-error', m); tk.emit('toast:show', { message: m, kind: 'error' }); }
});

signupForm.addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const email = $('signup-email').value.trim();
  const password = $('signup-password').value;
  const display_name = $('signup-name').value.trim();
  setErr('signup-error', ''); setErr('signup-email-error', ''); setErr('signup-password-error', ''); setErr('signup-name-error', '');
  let ok = true;
  if (!email) { setErr('signup-email-error', 'Email is required.'); ok = false; }
  else if (!validEmail(email)) { setErr('signup-email-error', 'Enter a valid email address.'); ok = false; }
  if (!password) { setErr('signup-password-error', 'Password is required.'); ok = false; }
  else if (password.length < 6) { setErr('signup-password-error', 'Password must be at least 6 characters.'); ok = false; }
  if (!ok) return;
  const payload = { email: email, password: password };
  if (display_name) payload.display_name = display_name;
  const res = await tk.call('signup', payload);
  if (res && res.ok) { onSuccess(res.data && res.data.user, 'Account created successfully.'); }
  else { const m = errText(res, 'Signup failed.'); setErr('signup-error', m); tk.emit('toast:show', { message: m, kind: 'error' }); }
});

(async () => {
  try {
    const res = await tk.call('check_session', {});
    if (res && res.ok && res.data && res.data.user) onSuccess(res.data.user, 'Welcome back.');
  } catch (e) { /* no active session */ }
})();
