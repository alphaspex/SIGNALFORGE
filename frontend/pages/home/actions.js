(function () {
  function onProfileResult(payload) {
    if (!payload || payload.profile_completed !== true) {
      tk.navigate('set-profile');
    }
  }

  if (typeof tk.on === 'function') {
    tk.on('home-profile-result', onProfileResult);
  } else if (typeof tk.listen === 'function') {
    tk.listen('home-profile-result', onProfileResult);
  }

  var token = tk.getState('auth_token');
  if (!token) {
    tk.navigate('login-register');
    return;
  }

  tk.emit('home-need-profile', {});
})();
