const statusEl = document.getElementById('home-status');

function showStatus(kind, message) {
  if (!statusEl) return;
  statusEl.setAttribute('kind', kind);
  statusEl.removeAttribute('hidden');
  statusEl.textContent = message;
}

function hideStatus() {
  if (!statusEl) return;
  statusEl.setAttribute('hidden', '');
  statusEl.textContent = '';
}

function extractData(res) {
  if (!res || typeof res !== 'object') return null;
  if (res.data && typeof res.data === 'object' && ('profile_filled' in res.data || 'email' in res.data)) {
    return res.data;
  }
  if (Array.isArray(res.results)) {
    for (let i = 0; i < res.results.length; i++) {
      const r = res.results[i];
      if (r && r.data && typeof r.data === 'object' && ('profile_filled' in r.data || 'email' in r.data)) {
        return r.data;
      }
    }
    for (let i = 0; i < res.results.length; i++) {
      const r = res.results[i];
      if (r && r.data && typeof r.data === 'object') return r.data;
    }
  }
  return null;
}

function hasStatus(res, status) {
  if (!res || typeof res !== 'object') return false;
  if (res.status === status) return true;
  if (Array.isArray(res.results)) {
    for (let i = 0; i < res.results.length; i++) {
      if (res.results[i] && res.results[i].status === status) return true;
    }
  }
  return false;
}

function isFailure(res) {
  if (!res || typeof res !== 'object') return true;
  if (res.ok === false) return true;
  if (Array.isArray(res.results) && res.results.length > 0) {
    for (let i = 0; i < res.results.length; i++) {
      const r = res.results[i];
      if (r && r.ok === false) return true;
      if (r && typeof r.status === 'number' && r.status >= 400) return true;
    }
  }
  return false;
}

async function runGuard() {
  showStatus('info', 'Loading...');
  let res = null;
  try {
    res = await tk.emit('profile_me', {});
  } catch (e) {
    res = null;
  }
  const token = tk.getState('auth_token');
  if (!token) {
    showStatus('error', 'You are not signed in. Please sign in to continue.');
    await tk.emit('unauthenticated', {});
    tk.navigate('login-register');
    return;
  }
  if (hasStatus(res, 401)) {
    showStatus('error', 'Your session has expired. Please sign in again.');
    await tk.emit('unauthenticated', {});
    tk.navigate('login-register');
    return;
  }
  const data = extractData(res);
  if (!data || isFailure(res)) {
    showStatus('error', 'Unable to verify your profile. Please try again.');
    return;
  }
  if (data.profile_filled === false) {
    showStatus('info', 'Please complete your profile to continue.');
    await tk.emit('profile-incomplete', {});
    tk.navigate('set-profile');
    return;
  }
  if (data.profile_filled === true) {
    const email = data.email;
    const userId = data.user_id;
    if (typeof email !== 'string' || typeof userId !== 'number') {
      showStatus('error', 'Unable to verify your profile. Please try again.');
      return;
    }
    tk.setState('user_email', email);
    tk.setState('user_id', userId);
    tk.setState('profile_filled', true);
    hideStatus();
    await tk.emit('profile-verified', { email: email, profile_filled: true, user_id: userId });
    return;
  }
  showStatus('error', 'Unable to verify your profile. Please try again.');
}

tk.on('auth-changed', function () {
  runGuard();
});

runGuard();
