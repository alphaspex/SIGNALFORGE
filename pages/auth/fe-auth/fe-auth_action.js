// >>> initAuth
function initAuth(ctx) { return (
(ctx) => { const params = new URLSearchParams(window.location.search); let mode = params.get('mode'); if (mode !== 'login' && mode !== 'signup') { mode = 'signup'; } ctx.shapeQuery('fe-auth', 'setMode', { mode: mode }); ctx.shapeQuery('fe-auth', 'clearValidation', {}); ctx.shapeQuery('fe-auth', 'clearBackendError', {}); }
)(ctx); }
// <<< initAuth

// >>> wireModeToggle
function wireModeToggle(ctx) { return (
(ctx) => { ctx.declareSignal('AUTH_MODE_CHANGED', { mode: 'string' }, 'auth mode toggled'); ctx.on('click', 'auth-goto-login', () => { ctx.shapeQuery('fe-auth', 'setMode', { mode: 'login' }); ctx.shapeQuery('fe-auth', 'clearValidation', {}); ctx.shapeQuery('fe-auth', 'clearBackendError', {}); ctx.emit('AUTH_MODE_CHANGED', { mode: 'login' }); }); ctx.on('click', 'auth-goto-signup', () => { ctx.shapeQuery('fe-auth', 'setMode', { mode: 'signup' }); ctx.shapeQuery('fe-auth', 'clearValidation', {}); ctx.shapeQuery('fe-auth', 'clearBackendError', {}); ctx.emit('AUTH_MODE_CHANGED', { mode: 'signup' }); }); }
)(ctx); }
// <<< wireModeToggle

// >>> wireSubmit
function wireSubmit(ctx) { return (
(ctx) => { ctx.declareSignal('AUTH_SIGNUP_REQUEST', { email: 'string', password: 'string', name: 'string' }, 'signup request to srv-auth'); ctx.declareSignal('AUTH_LOGIN_REQUEST', { email: 'string', password: 'string' }, 'login request to srv-auth'); ctx.declareSignal('AUTH_FAILED', { error: 'string' }, 'client validation failed'); let submitting = false; ctx.on('submit', 'auth-form', (data) => { if (submitting) { return; } const raw = data || {}; const email = String(raw.email || '').trim(); const password = String(raw.password || ''); const name = String(raw.name || '').trim(); ctx.shapeQuery('fe-auth', 'clearValidation', {}); ctx.shapeQuery('fe-auth', 'clearBackendError', {}); const emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]+$/; if (!email) { ctx.shapeQuery('fe-auth', 'showValidation', { message: 'Email is required.' }); ctx.emit('AUTH_FAILED', { error: 'email_required' }); return; } if (!emailRe.test(email)) { ctx.shapeQuery('fe-auth', 'showValidation', { message: 'Enter a valid email address.' }); ctx.emit('AUTH_FAILED', { error: 'email_invalid' }); return; } if (!password) { ctx.shapeQuery('fe-auth', 'showValidation', { message: 'Password is required.' }); ctx.emit('AUTH_FAILED', { error: 'password_required' }); return; } submitting = true; ctx.shapeQuery('fe-auth', 'setLoading', { loading: true }); const mode = ctx.shapeQuery('fe-auth', 'getMode', {}); if (mode === 'login') { ctx.emit('AUTH_LOGIN_REQUEST', { email: email, password: password }); } else { ctx.emit('AUTH_SIGNUP_REQUEST', { email: email, password: password, name: name }); } }); ctx.onRouteError('auth-signup', () => { submitting = false; }); ctx.onRouteError('auth-login', () => { submitting = false; }); ctx.onRouteSuccess('auth-signup', () => { submitting = false; }); ctx.onRouteSuccess('auth-login', () => { submitting = false; }); }
)(ctx); }
// <<< wireSubmit

// >>> onRouteSuccess
function onRouteSuccess(ctx) { return (
(ctx, result) => { ctx.declareSignal('AUTH_SUCCEEDED', { token: 'string' }, 'auth succeeded'); ctx.declareSignal('AUTH_FAILED', { error: 'string' }, 'auth session incomplete'); ctx.shapeQuery('fe-auth', 'setLoading', { loading: false }); const data = (result && result.data) || result || {}; const token = data.token; const user = data.user; if (!token || !user) { ctx.shapeQuery('fe-auth', 'showBackendError', { message: 'Authentication succeeded but session was incomplete. Please try again.' }); ctx.emit('AUTH_FAILED', { error: 'incomplete_session' }); return; } try { localStorage.setItem('flowboard_token', token); localStorage.setItem('flowboard_user', JSON.stringify(user)); } catch (e) { ctx.shapeQuery('fe-auth', 'showBackendError', { message: 'Could not save session. Please enable storage and try again.' }); ctx.emit('AUTH_FAILED', { error: 'storage_failed' }); return; } ctx.emit('AUTH_SUCCEEDED', { token: token }); window.location.href = '?page=dashboard'; }
)(ctx); }
// <<< onRouteSuccess

// >>> onRouteError
function onRouteError(ctx) { return (
(ctx, error) => { ctx.declareSignal('AUTH_FAILED', { error: 'string' }, 'auth backend failed'); const msg = (error && (error.message || error.error)) || 'Authentication failed. Please try again.'; ctx.shapeQuery('fe-auth', 'setLoading', { loading: false }); ctx.shapeQuery('fe-auth', 'showBackendError', { message: msg }); ctx.emit('AUTH_FAILED', { error: msg }); }
)(ctx); }
// <<< onRouteError
