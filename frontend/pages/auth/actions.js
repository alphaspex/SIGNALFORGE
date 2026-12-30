const $ = (id) => document.getElementById(id);
function setErr(id, msg) { const el = $(id); if (!el) return; el.textContent = msg || ''; el.hidden = !msg; }
function toast(message, type) { tk.emit('toast:show', { message: message, text: message, type: type || 'success' }); }
function errMsg(res, fallback) {
  if (!res) return fallback;
  if (typeof res.error === 'string' && res.error) return res.error;
  if (res.error && res.error.message) return res.error.message;
  if (res.data && typeof res.data.error === 'string') return res.data.error;
  if (res.data && res.data.message) return res.data.message;
  return fallback;
}
function validEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v); }
function clearAllErrors() {
  setErr('loginError', ''); setErr('signupError', '');
  setErr('loginEmailError', ''); setErr('loginPasswordError', '');
  setErr('signupNameError', ''); setErr('signupEmailError', '');
  setErr('signupPasswordError', ''); setErr('signupConfirmError', '');
}
function showTab(login) {
  clearAllErrors();
  $('loginPanel').hidden = !login;
  $('signupPanel').hidden = login;
  $('loginTab').style.background = login ? 'var(--sh-primary)' : 'var(--sh-surface-2)';
  $('loginTab').style.color = login ? 'var(--sh-primary-text)' : 'var(--sh-text)';
  $('signupTab').style.background = login ? 'var(--sh-surface-2)' : 'var(--sh-primary)';
  $('signupTab').style.color = login ? 'var(--sh-text)' : 'var(--sh-primary-text)';
}
function onSuccess(user, msg) {
  tk.setState('user', user);
  tk.emit('auth:changed', { user: user });
  if (msg) toast(msg, 'success');
  tk.navigate('board');
}
$('loginTab').addEventListener('click', () => showTab(true));
$('signupTab').addEventListener('click', () => showTab(false));
['loginEmail','loginPassword','signupName','signupEmail','signupPassword','signupConfirm'].forEach((id) => {
  const el = $(id); if (el) el.addEventListener('input', clearAllErrors);
});
showTab(true);
(async () => {
  try {
    const res = await tk.call('auth_me', {});
    if (res && res.ok && res.data && res.data.user) onSuccess(res.data.user, null);
  } catch (e) {}
})();
$('loginForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  clearAllErrors();
  const email = $('loginEmail').value.trim();
  const password = $('loginPassword').value;
  let ok = true;
  if (!email) { setErr('loginEmailError', 'Email is required'); ok = false; }
  else if (!validEmail(email)) { setErr('loginEmailError', 'Enter a valid email'); ok = false; }
  if (!password) { setErr('loginPasswordError', 'Password is required'); ok = false; }
  else if (password.length < 6) { setErr('loginPasswordError', 'Password must be at least 6 characters'); ok = false; }
  if (!ok) return;
  const btn = $('loginSubmit'); btn.disabled = true;
  try {
    const res = await tk.call('auth_login', { email: email, password: password });
    if (res && res.ok && res.data && res.data.user) { onSuccess(res.data.user, 'Logged in successfully'); return; }
    setErr('signupError', '');
    setErr('loginError', errMsg(res, 'Login failed'));
  } catch (err) {
    setErr('signupError', '');
    setErr('loginError', errMsg(err, 'Login failed'));
  }
  finally { btn.disabled = false; }
});
$('signupForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  clearAllErrors();
  const display_name = $('signupName').value.trim();
  const email = $('signupEmail').value.trim();
  const password = $('signupPassword').value;
  const confirm = $('signupConfirm').value;
  let ok = true;
  if (!email) { setErr('signupEmailError', 'Email is required'); ok = false; }
  else if (!validEmail(email)) { setErr('signupEmailError', 'Enter a valid email'); ok = false; }
  if (!password) { setErr('signupPasswordError', 'Password is required'); ok = false; }
  else if (password.length < 6) { setErr('signupPasswordError', 'Password must be at least 6 characters'); ok = false; }
  if (!confirm) { setErr('signupConfirmError', 'Please confirm your password'); ok = false; }
  else if (confirm !== password) { setErr('signupConfirmError', 'Passwords do not match'); ok = false; }
  if (!ok) return;
  const btn = $('signupSubmit'); btn.disabled = true;
  try {
    const res = await tk.call('auth_signup', { display_name: display_name || undefined, email: email, password: password });
    if (res && res.ok && res.data && res.data.user) { onSuccess(res.data.user, 'Account created successfully'); return; }
    setErr('loginError', '');
    setErr('signupError', errMsg(res, 'Signup failed'));
  } catch (err) {
    setErr('loginError', '');
    setErr('signupError', errMsg(err, 'Signup failed'));
  }
  finally { btn.disabled = false; }
});
