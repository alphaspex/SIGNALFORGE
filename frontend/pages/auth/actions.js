let mode = 'login';

function showError(msg) {
  const el = document.getElementById('auth-error');
  if (!el) return;
  el.textContent = msg || 'Something went wrong. Please try again.';
  el.classList.add('show');
}
function hideError() {
  const el = document.getElementById('auth-error');
  if (el) { el.textContent = ''; el.classList.remove('show'); }
}
function setMode(next) {
  mode = next;
  const isLogin = mode === 'login';
  document.getElementById('tab-login').classList.toggle('active', isLogin);
  document.getElementById('tab-register').classList.toggle('active', !isLogin);
  document.getElementById('field-name').style.display = isLogin ? 'none' : 'block';
  document.getElementById('auth-title').textContent = isLogin ? 'Welcome back' : 'Create account';
  document.getElementById('auth-subtitle').textContent = isLogin ? 'Sign in to ClipVault to access your snippets.' : 'Register for ClipVault to start saving snippets.';
  document.getElementById('auth-submit').textContent = isLogin ? 'Login' : 'Register';
  document.getElementById('auth-name').required = !isLogin;
  hideError();
}
function handleSuccess(res) {
  const data = (res && res.data) || {};
  if (data.token) tk.setAuthToken(data.token);
  tk.emit('auth:changed', { user: data.user || null });
  tk.navigate('vault');
}
async function checkSession() {
  try {
    const res = await tk.call('auth_me', {});
    if (res && res.ok && res.data && res.data.user) tk.navigate('vault');
  } catch (e) {}
}
const tabLogin = document.getElementById('tab-login');
const tabRegister = document.getElementById('tab-register');
const demoBtn = document.getElementById('auth-demo');
const form = document.getElementById('auth-form');
if (tabLogin) tabLogin.addEventListener('click', function () { setMode('login'); });
if (tabRegister) tabRegister.addEventListener('click', function () { setMode('register'); });
if (demoBtn) demoBtn.addEventListener('click', function () {
  setMode('login');
  document.getElementById('auth-email').value = 'demo@clipvault.dev';
  document.getElementById('auth-password').value = 'demo1234';
});
if (form) form.addEventListener('submit', async function (ev) {
  ev.preventDefault();
  hideError();
  const email = document.getElementById('auth-email').value.trim();
  const password = document.getElementById('auth-password').value;
  const name = document.getElementById('auth-name').value.trim();
  const btn = document.getElementById('auth-submit');
  if (!email || !password) { showError('Email and password are required.'); return; }
  if (mode === 'register' && !name) { showError('Name is required to register.'); return; }
  if (btn) btn.disabled = true;
  try {
    const res = mode === 'login'
      ? await tk.call('auth_login', { email: email, password: password })
      : await tk.call('auth_register', { email: email, name: name, password: password });
    if (res && res.ok) { handleSuccess(res); return; }
    const msg = (res && (res.error || (res.data && (res.data.error || res.data.message)))) || 'Authentication failed. Please check your credentials.';
    showError(typeof msg === 'string' ? msg : 'Authentication failed. Please check your credentials.');
  } catch (e) {
    showError('Authentication failed. Please try again.');
  } finally {
    if (btn) btn.disabled = false;
  }
});
tk.on('auth:changed', function (payload) {
  if (payload && payload.user) tk.navigate('vault');
});
checkSession();
