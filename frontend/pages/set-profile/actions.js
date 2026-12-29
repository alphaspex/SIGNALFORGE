(function () {
  var firstNameEl = document.getElementById('profile-first-name');
  var lastNameEl = document.getElementById('profile-last-name');
  var ageEl = document.getElementById('profile-age');
  var nicknameEl = document.getElementById('profile-nickname');
  var saveBtn = document.getElementById('profile-save-btn');
  var errorEl = document.getElementById('profile-error');
  var loadingEl = document.getElementById('profile-loading');

  function showLoading() {
    if (loadingEl) loadingEl.removeAttribute('hidden');
  }
  function hideLoading() {
    if (loadingEl) loadingEl.setAttribute('hidden', '');
  }
  function hideError() {
    if (errorEl) {
      errorEl.setAttribute('hidden', '');
      errorEl.textContent = '';
    }
  }
  function showError(message) {
    if (errorEl) {
      errorEl.removeAttribute('hidden');
      errorEl.textContent = message;
    }
  }
  function firstResult(res) {
    if (res && Array.isArray(res.results) && res.results.length) return res.results[0];
    return null;
  }
  function resultData(res) {
    var r = firstResult(res);
    if (r && r.data !== undefined && r.data !== null) return r.data;
    if (res && res.data !== undefined && res.data !== null) return res.data;
    if (r && r.outputs !== undefined && r.outputs !== null) return r.outputs;
    return {};
  }
  function resultStatus(res) {
    var r = firstResult(res);
    if (r && typeof r.status === 'number') return r.status;
    if (res && typeof res.status === 'number') return res.status;
    return 0;
  }
  function resultOk(res) {
    if (!res) return false;
    var r = firstResult(res);
    if (r && typeof r.ok === 'boolean') return r.ok;
    if (typeof res.ok === 'boolean') return res.ok;
    return false;
  }
  function errorMessage(res, fallback) {
    var data = resultData(res);
    if (data && typeof data === 'object') {
      if (typeof data.message === 'string' && data.message) return data.message;
      if (typeof data.error === 'string' && data.error) return data.error;
    }
    if (typeof data === 'string' && data) return data;
    if (res && typeof res.message === 'string' && res.message) return res.message;
    if (res && typeof res.error === 'string' && res.error) return res.error;
    return fallback;
  }
  function is401(res) {
    var status = resultStatus(res);
    if (status === 401) return true;
    var msg = errorMessage(res, '').toLowerCase();
    return msg.indexOf('401') !== -1 || msg.indexOf('unauthorized') !== -1;
  }
  function navigateTo(page) {
    if (tk && typeof tk.navigate === 'function') {
      try { tk.navigate(page); } catch (e) {}
    }
  }
  async function redirectLoginRegister() {
    hideLoading();
    await tk.emit('redirect-login-register', {});
    navigateTo('login-register');
  }
  async function redirectHome() {
    await tk.emit('redirect-home', {});
    navigateTo('home');
  }

  async function loadProfile() {
    showLoading();
    hideError();
    var token = null;
    try { token = tk.getState('auth_token'); } catch (e) {}
    if (!token) {
      await redirectLoginRegister();
      return;
    }
    var res = await tk.emit('load-profile', {});
    if (!resultOk(res)) {
      if (is401(res)) {
        await redirectLoginRegister();
        return;
      }
      var message = errorMessage(res, 'Failed to load profile');
      await tk.emit('profile-load-error', { message: message });
      showError(message);
      hideLoading();
      return;
    }
    var data = resultData(res) || {};
    if (data.profile_filled === true) {
      hideLoading();
      await redirectHome();
      return;
    }
    var payload = {
      age: (data.age === undefined ? null : data.age),
      email: (data.email === undefined ? '' : data.email),
      first_name: (data.first_name === undefined ? null : data.first_name),
      last_name: (data.last_name === undefined ? null : data.last_name),
      nickname: (data.nickname === undefined ? null : data.nickname),
      profile_filled: !!data.profile_filled,
      user_id: (data.user_id === undefined ? null : data.user_id)
    };
    await tk.emit('profile-loaded', payload);
    if (firstNameEl && data.first_name !== null && data.first_name !== undefined) firstNameEl.value = String(data.first_name);
    if (lastNameEl && data.last_name !== null && data.last_name !== undefined) lastNameEl.value = String(data.last_name);
    if (ageEl && data.age !== null && data.age !== undefined) ageEl.value = String(data.age);
    if (nicknameEl && data.nickname !== null && data.nickname !== undefined) nicknameEl.value = String(data.nickname);
    try { tk.setState('user_email', data.email); } catch (e) {}
    try { tk.setState('user_id', data.user_id); } catch (e) {}
    try { tk.setState('profile_filled', data.profile_filled); } catch (e) {}
    hideLoading();
  }

  if (saveBtn) {
    saveBtn.addEventListener('click', async function () {
      var firstName = firstNameEl ? String(firstNameEl.value || '').trim() : '';
      var lastName = lastNameEl ? String(lastNameEl.value || '').trim() : '';
      var nickname = nicknameEl ? String(nicknameEl.value || '').trim() : '';
      var ageRaw = ageEl ? String(ageEl.value || '').trim() : '';
      var age = parseInt(ageRaw, 10);
      var validationMessage = '';
      if (!firstName) validationMessage = 'First name is required';
      else if (!lastName) validationMessage = 'Last name is required';
      else if (!nickname) validationMessage = 'Nickname is required';
      else if (!ageRaw || isNaN(age) || String(age) !== ageRaw.replace(/^0+(?=\d)/, '') && age <= 0) validationMessage = 'Age must be a positive integer';
      else if (age <= 0 || !Number.isInteger(age)) validationMessage = 'Age must be a positive integer';
      if (validationMessage) {
        await tk.emit('profile-save-error', { message: validationMessage });
        showError(validationMessage);
        return;
      }
      hideError();
      saveBtn.disabled = true;
      showLoading();
      var res = await tk.emit('save-profile', {
        age: age,
        first_name: firstName,
        last_name: lastName,
        nickname: nickname
      });
      if (!resultOk(res)) {
        var message = errorMessage(res, 'Failed to save profile');
        var unauthorized = is401(res);
        await tk.emit('profile-save-error', { message: message });
        showError(message);
        saveBtn.disabled = false;
        hideLoading();
        if (unauthorized) {
          await redirectLoginRegister();
        }
        return;
      }
      var data = resultData(res) || {};
      var savedPayload = {
        age: data.age,
        email: data.email,
        first_name: data.first_name,
        last_name: data.last_name,
        nickname: data.nickname,
        profile_filled: data.profile_filled,
        user_id: data.user_id
      };
      try { tk.setState('profile_filled', true); } catch (e) {}
      try { tk.setState('user_email', data.email); } catch (e) {}
      try { tk.setState('user_id', data.user_id); } catch (e) {}
      await tk.emit('profile-saved', savedPayload);
      hideLoading();
      await redirectHome();
    });
  }

  tk.on('auth-changed', async function () {
    var token = null;
    try { token = tk.getState('auth_token'); } catch (e) {}
    if (token) {
      await loadProfile();
    }
  });

  loadProfile();
})();
