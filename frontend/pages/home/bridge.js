tk.registerEndpoint('profile_me', '/api/profile/me', {}, 'profile_me', { method: 'GET' });

tk.registerRoute('unauthenticated', 'login-register');
tk.registerRoute('profile-incomplete', 'set-profile');

tk.registerValidator(function (payload, signal) {
  if (signal === 'profile_me') {
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) {
      return { ok: false, error: 'profile_me payload must be an object' };
    }
    return { ok: true };
  }
  return { ok: true };
});
