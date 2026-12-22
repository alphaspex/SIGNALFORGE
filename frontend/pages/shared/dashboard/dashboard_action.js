// >>> initDashboard
function initDashboard(ctx) { return (
(ctx) => {
  const getUserId = () => {
    try {
      const direct = localStorage.getItem('userId');
      if (direct) return direct;
      const raw = localStorage.getItem('user');
      if (raw) { const u = JSON.parse(raw); if (u && (u.userId || u.id)) return String(u.userId || u.id); }
    } catch (e) {}
    const root = document.getElementById('dashboard-root');
    return root && root.getAttribute('data-user-id') ? root.getAttribute('data-user-id') : '';
  };
  const unwrap = (r) => {
    if (!r) return null;
    if (Array.isArray(r)) return r;
    if (r.ok === false) return null;
    if (r.data !== undefined) return r.data;
    return r;
  };
  const setState = (key, value) => {
    const root = document.getElementById('dashboard-root');
    if (root) root.setAttribute(key, typeof value === 'string' ? value : JSON.stringify(value));
  };
  const asArray = (v, keys) => {
    if (Array.isArray(v)) return v;
    if (v && typeof v === 'object') { for (const k of keys) if (Array.isArray(v[k])) return v[k]; }
    return [];
  };
  const load = async () => {
    const userId = getUserId();
    setState('data-loading', 'true');
    let bookings = [], favorites = [], profile = null;
    try {
      const [bRes, fRes, pRes] = await Promise.allSettled([
        ctx.emit('FETCH_BOOKINGS', { userId }),
        ctx.emit('FETCH_FAVORITES', {}),
        ctx.emit('FETCH_PROFILE', {})
      ]);
      if (bRes.status === 'fulfilled') bookings = asArray(unwrap(bRes.value), ['bookings','items','results']);
      else setState('data-bookings-error', String(bRes.reason && bRes.reason.message || bRes.reason || 'Failed to load bookings'));
      if (fRes.status === 'fulfilled') favorites = asArray(unwrap(fRes.value), ['favorites','items','results']);
      else setState('data-favorites-error', String(fRes.reason && fRes.reason.message || fRes.reason || 'Failed to load favorites'));
      if (pRes.status === 'fulfilled') { const p = unwrap(pRes.value); profile = (p && typeof p === 'object') ? (p.user || p.profile || p) : null; }
      else setState('data-profile-error', String(pRes.reason && pRes.reason.message || pRes.reason || 'Failed to load profile'));
      if (bRes.status === 'fulfilled' && bRes.value && bRes.value.ok === false) setState('data-bookings-error', String(bRes.value.error || 'Failed to load bookings'));
      if (fRes.status === 'fulfilled' && fRes.value && fRes.value.ok === false) setState('data-favorites-error', String(fRes.value.error || 'Failed to load favorites'));
      if (pRes.status === 'fulfilled' && pRes.value && pRes.value.ok === false) setState('data-profile-error', String(pRes.value.error || 'Failed to load profile'));
    } catch (err) {
      setState('data-error', String(err && err.message || err || 'Failed to load dashboard'));
    } finally {
      setState('data-loading', 'false');
    }
    const statsGrid = document.getElementById('dashboard-statistics-grid');
    if (statsGrid) statsGrid.textContent = 'Total Bookings: ' + bookings.length + ' | Total Favorites: ' + favorites.length;
    try {
      const listEl = ctx.shapeQuery('dashboard', 'getBookingsList');
      if (listEl) {
        if (bookings.length) { const r = ctx.shapeQuery('dashboard', 'injectBookingCards', bookings); if (r && typeof r.then === 'function') await r; if (!listEl.children.length) listEl.textContent = bookings.length + ' booking(s)'; }
        else listEl.textContent = 'No bookings found.';
      }
    } catch (e) { setState('data-bookings-error', String(e && e.message || e)); }
    try {
      const gridEl = ctx.shapeQuery('dashboard', 'getFavoritesGrid');
      if (gridEl) {
        if (favorites.length) { const r = ctx.shapeQuery('dashboard', 'injectFavoriteCards', favorites); if (r && typeof r.then === 'function') await r; if (!gridEl.children.length) gridEl.textContent = favorites.length + ' favorite(s)'; }
        else gridEl.textContent = 'No favorites found.';
      }
    } catch (e) { setState('data-favorites-error', String(e && e.message || e)); }
    try {
      const sectionEl = ctx.shapeQuery('dashboard', 'getProfileSection');
      const target = sectionEl || document.getElementById('dashboard-profile-content');
      if (target) target.textContent = profile ? ('Profile: ' + (profile.name || '') + ' | ' + (profile.email || '') + ' | ' + (profile.location || '')) : 'No profile data available.';
    } catch (e) { setState('data-profile-error', String(e && e.message || e)); }
    setState('data-bookings-count', String(bookings.length));
    setState('data-favorites-count', String(favorites.length));
  };
  load();
}
)(ctx); }
// <<< initDashboard

// >>> wireBookingCancellation
function wireBookingCancellation(ctx) { return (
(ctx) => {
  const list = document.getElementById('dashboard-bookings-list');
  if (!list) return;
  const getUserId = () => {
    try { const d = localStorage.getItem('userId'); if (d) return d; const raw = localStorage.getItem('user'); if (raw) { const u = JSON.parse(raw); if (u && (u.userId || u.id)) return String(u.userId || u.id); } } catch (e) {}
    const root = document.getElementById('dashboard-root');
    return root && root.getAttribute('data-user-id') ? root.getAttribute('data-user-id') : '';
  };
  list.addEventListener('click', async (event) => {
    const btn = event.target && event.target.closest ? event.target.closest('[data-action="cancel-booking"],[data-cancel-booking]') : null;
    if (!btn) return;
    event.preventDefault();
    const bookingId = btn.getAttribute('data-booking-id') || btn.getAttribute('data-id') || btn.getAttribute('data-bookingId') || '';
    if (!bookingId) return;
    const userId = getUserId();
    const root = document.getElementById('dashboard-root');
    if (root) { root.setAttribute('data-loading', 'cancel'); root.setAttribute('data-error', ''); }
    try {
      const result = await ctx.emit('CANCEL_BOOKING', { bookingId: String(bookingId), userId });
      if (result && result.ok === false) { if (root) root.setAttribute('data-error', String(result.error || 'Failed to cancel booking')); return; }
      const refreshed = await ctx.emit('FETCH_BOOKINGS', { userId });
      const data = refreshed && refreshed.data !== undefined ? refreshed.data : refreshed;
      const bookings = Array.isArray(data) ? data : (data && Array.isArray(data.bookings) ? data.bookings : []);
      try {
        const listEl = ctx.shapeQuery('dashboard', 'getBookingsList');
        if (listEl) {
          if (bookings.length) { const r = ctx.shapeQuery('dashboard', 'injectBookingCards', bookings); if (r && typeof r.then === 'function') await r; }
          else listEl.textContent = 'No bookings found.';
        }
      } catch (e) {}
    } catch (err) {
      if (root) root.setAttribute('data-error', String(err && err.message || err || 'Failed to cancel booking'));
    } finally {
      if (root) root.setAttribute('data-loading', 'false');
    }
  });
}
)(ctx); }
// <<< wireBookingCancellation

// >>> wireProfileUpdate
function wireProfileUpdate(ctx) { return (
(ctx) => {
  const content = document.getElementById('dashboard-profile-content');
  if (!content) return;
  const getUserId = () => {
    try { const d = localStorage.getItem('userId'); if (d) return d; const raw = localStorage.getItem('user'); if (raw) { const u = JSON.parse(raw); if (u && (u.userId || u.id)) return String(u.userId || u.id); } } catch (e) {}
    const root = document.getElementById('dashboard-root');
    return root && root.getAttribute('data-user-id') ? root.getAttribute('data-user-id') : '';
  };
  content.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!form || typeof form !== 'object') return;
    event.preventDefault();
    let name = '', email = '', location = '';
    try {
      const fd = new FormData(form);
      name = String(fd.get('name') || ''); email = String(fd.get('email') || ''); location = String(fd.get('location') || '');
    } catch (e) {
      const q = (n) => { const el = form.querySelector ? form.querySelector('[name="' + n + '"]') : null; return el ? String(el.value || '') : ''; };
      name = q('name'); email = q('email'); location = q('location');
    }
    const root = document.getElementById('dashboard-root');
    if (!name.trim() || !email.trim()) { if (root) root.setAttribute('data-error', 'Name and email are required'); return; }
    if (root) { root.setAttribute('data-loading', 'profile'); root.setAttribute('data-error', ''); }
    try {
      const result = await ctx.emit('UPDATE_PROFILE', { operation: 'update_profile', status: 'submitted', userId: getUserId(), name: name.trim(), email: email.trim(), location: location.trim() });
      if (result && result.ok === false) { if (root) root.setAttribute('data-error', String(result.error || 'Failed to update profile')); return; }
      const data = result && result.data !== undefined ? result.data : result;
      const profile = data && typeof data === 'object' ? (data.user || data.profile || data) : null;
      try {
        const sectionEl = ctx.shapeQuery('dashboard', 'getProfileSection');
        const target = sectionEl || content;
        if (target) target.textContent = 'Profile: ' + ((profile && profile.name) || name) + ' | ' + ((profile && profile.email) || email) + ' | ' + ((profile && profile.location) || location);
      } catch (e) {}
      if (root) root.setAttribute('data-profile-updated', 'true');
    } catch (err) {
      if (root) root.setAttribute('data-error', String(err && err.message || err || 'Failed to update profile'));
    } finally {
      if (root) root.setAttribute('data-loading', 'false');
    }
  });
}
)(ctx); }
// <<< wireProfileUpdate
