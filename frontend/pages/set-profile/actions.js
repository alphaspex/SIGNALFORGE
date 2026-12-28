(function () {
  function getEl(id) {
    return document.getElementById(id);
  }

  function showMessage(text, isError) {
    var msg = getEl('profile-message');
    if (!msg) return;
    msg.textContent = text || '';
    msg.style.color = isError ? 'var(--sh-color-error)' : '';
  }

  function navigateTo(slug) {
    try {
      if (tk && typeof tk.navigate === 'function') {
        tk.navigate(slug);
        return;
      }
    } catch (e) {}
    try {
      window.location.hash = '#/' + slug;
    } catch (e) {}
  }

  function navigateLogin() {
    navigateTo('login-register');
  }

  function navigateHome() {
    navigateTo('home');
  }

  function getToken() {
    try {
      if (tk && typeof tk.getState === 'function') return tk.getState('auth_token');
    } catch (e) {}
    return null;
  }

  function listen(name, handler) {
    try {
      if (tk && typeof tk.on === 'function') {
        tk.on(name, handler);
        return;
      }
    } catch (e) {}
    try {
      if (tk && typeof tk.listen === 'function') {
        tk.listen(name, handler);
      }
    } catch (e) {}
  }

  function emitSignal(name, payload) {
    try {
      if (tk && typeof tk.emit === 'function') {
        var result = tk.emit(name, payload);
        if (result && typeof result.catch === 'function') result.catch(function () {});
        return result;
      }
    } catch (e) {}
    return null;
  }

  // Listen: profile-me-response
  listen('profile-me-response', function (payload) {
    var data = payload || {};
    // Some bridges may nest payload under data/body; normalize shallowly
    if (data.data && typeof data.data === 'object' && !data.profile && !data.profile_completed && data.status === undefined) {
      data = data.data;
    }
    if (data.status === 401 || data.error === 'unauthorized') {
      // Only navigate on 401 when not ok, per spec error handling
      if (!data.ok) {
        navigateLogin();
        return;
      }
    }
    if (data.profile_completed === true) {
      navigateHome();
      return;
    }
    if (data.profile && typeof data.profile === 'object') {
      var firstNameEl = getEl('first-name');
      var lastNameEl = getEl('last-name');
      var ageEl = getEl('age');
      var nicknameEl = getEl('nickname');
      if (firstNameEl && data.profile.first_name != null) firstNameEl.value = String(data.profile.first_name);
      if (lastNameEl && data.profile.last_name != null) lastNameEl.value = String(data.profile.last_name);
      if (ageEl && data.profile.age != null) ageEl.value = String(data.profile.age);
      if (nicknameEl && data.profile.nickname != null) nicknameEl.value = String(data.profile.nickname);
      showMessage('', false);
      return;
    }
    if (!data.ok && data.error) {
      showMessage(String(data.error), true);
      return;
    }
    if (!data.ok && data.status && data.status >= 400) {
      showMessage('Failed to load profile', true);
    }
  });

  // Listen: profile-save-response
  listen('profile-save-response', function (payload) {
    var data = payload || {};
    if (data.data && typeof data.data === 'object' && data.ok === undefined && data.status === undefined) {
      data = data.data;
    }
    if (data.ok) {
      try {
        if (tk && typeof tk.setState === 'function') tk.setState('profile_completed', true);
      } catch (e) {}
      emitSignal('profile-saved', { profile_completed: true });
      navigateHome();
      return;
    }
    if (data.status === 401) {
      navigateLogin();
      return;
    }
    var errText = data.error || (data.body && data.body.error) || 'Failed to save profile';
    showMessage(String(errText), true);
  });

  // Listen: auth-changed
  listen('auth-changed', function () {
    var token = getToken();
    if (!token) {
      navigateLogin();
    }
  });

  // Save button binding
  var saveBtn = getEl('save-profile-btn');
  if (saveBtn) {
    saveBtn.addEventListener('click', function () {
      var firstNameEl = getEl('first-name');
      var lastNameEl = getEl('last-name');
      var ageEl = getEl('age');
      var nicknameEl = getEl('nickname');
      var firstName = firstNameEl ? String(firstNameEl.value || '').trim() : '';
      var lastName = lastNameEl ? String(lastNameEl.value || '').trim() : '';
      var ageRaw = ageEl ? String(ageEl.value || '').trim() : '';
      var nickname = nicknameEl ? String(nicknameEl.value || '').trim() : '';
      var ageNum = Number(ageRaw);
      var ageValid = ageRaw !== '' && Number.isInteger(ageNum) && ageNum > 0;
      if (!firstName || !lastName || !nickname || !ageValid) {
        showMessage('All fields required and age must be positive integer', true);
        return;
      }
      var token = getToken();
      if (!token) {
        navigateLogin();
        return;
      }
      showMessage('Saving...', false);
      emitSignal('request-profile-save', {
        first_name: firstName,
        last_name: lastName,
        age: parseInt(ageRaw, 10),
        nickname: nickname,
        token: token
      });
    });
  }

  // Init: auth check and load profile
  var authToken = getToken();
  if (!authToken) {
    navigateLogin();
    return;
  }
  showMessage('Loading...', false);
  emitSignal('request-profile-me', { token: authToken });
})();
