// >>> wire
function wire(ctx) { return (
(ctx) => {
  ctx.endpoint('authSignupApi','/auth/signup',{email:'string',password:'string',role:'string',confirm_password:'string'},'auth_signup');
  ctx.endpoint('authLoginApi','/auth/login',{email:'string',password:'string',role:'string'},'auth_login');
  ctx.endpoint('authGoogleApi','/auth/google',{},'auth_google');
  ctx.endpoint('authForgotPasswordApi','/auth/forgot-password',{email:'string'},'auth_forgot_password');
  ctx.endpoint('authMeApi','/auth/me',{},'auth_me');
  ctx.endpoint('authLogoutApi','/auth/logout',{},'auth_logout');
  ctx.route('AUTH_SIGNUP','authSignupApi');
  ctx.route('AUTH_LOGIN','authLoginApi');
  ctx.route('AUTH_GOOGLE','authGoogleApi');
  ctx.route('AUTH_FORGOT_PASSWORD','authForgotPasswordApi');
  ctx.route('AUTH_ME','authMeApi');
  ctx.route('AUTH_LOGOUT','authLogoutApi');
  ctx.validate('authSignupApi',{email:'email',password:'min:8',role:'required',confirm_password:'same:password'});
  ctx.validate('authLoginApi',{email:'email',password:'required',role:'required'});
  ctx.validate('authForgotPasswordApi',{email:'email'});
}
)(ctx); }
// <<< wire

// >>> handleAuthResponse
function handleAuthResponse(ctx) { return (
(ctx, res) => {
  if (!res || !res.success) {
    ctx.emit('AUTH_STATE_CHANGED', { authenticated: false, role: '', user: null });
    return { error: res && res.error ? res.error : 'Auth request failed' };
  }
  if (res.token) {
    ctx.setAuthHeader(res.token);
  }
  if (res.user) {
    ctx.emit('AUTH_STATE_CHANGED', { authenticated: true, role: res.user.role || '', user: res.user });
  }
  return res;
}
)(ctx); }
// <<< handleAuthResponse

// >>> handleAuthError
function handleAuthError(ctx) { return (
(ctx, err) => {
  ctx.emit('AUTH_STATE_CHANGED', { authenticated: false, role: '', user: null });
  return { error: err && err.message ? err.message : 'Auth request failed' };
}
)(ctx); }
// <<< handleAuthError
