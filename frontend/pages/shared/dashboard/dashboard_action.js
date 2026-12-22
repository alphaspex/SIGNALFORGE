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

// >>> wireReviews
function wireReviews(ctx) { return (
(ctx) => {
  const root = document.getElementById('dashboard-root');
  if (!root) return;
  const getUserId = () => {
    try { const d = localStorage.getItem('userId'); if (d) return d; const raw = localStorage.getItem('user'); if (raw) { const u = JSON.parse(raw); if (u && (u.userId || u.id || u.customerId)) return String(u.userId || u.id || u.customerId); } } catch (e) {}
    return root.getAttribute('data-user-id') || root.getAttribute('data-customer-id') || '';
  };
  const setState = (k, v) => { const r = document.getElementById('dashboard-root'); if (r) r.setAttribute(k, v); };
  const fieldVal = (scope, names) => {
    for (const n of names) {
      const el = scope && scope.querySelector ? scope.querySelector('[name="' + n + '"]') : null;
      if (el && el.value !== undefined && String(el.value).trim() !== '') return String(el.value).trim();
      if (scope && scope.getAttribute) { const a = scope.getAttribute('data-' + n) || scope.getAttribute('data-' + n.replace(/_/g, '-')); if (a) return a; }
    }
    return '';
  };
  const closestScope = (el) => {
    if (!el || !el.closest) return root;
    return el.closest('form') || el.closest('[data-review-id],[data-review_id],[data-service-id],[data-service_id]') || (el.parentElement || root);
  };
  const parseRating = (v) => { const n = Number(v); return Number.isFinite(n) ? n : NaN; };
  const handleCreate = async (scope, trigger) => {
    const serviceId = fieldVal(scope, ['serviceId','service_id']) || (trigger && (trigger.getAttribute('data-service-id') || trigger.getAttribute('data-service_id') || '')) || '';
    const customerId = fieldVal(scope, ['customerId','customer_id']) || getUserId();
    const rating = parseRating(fieldVal(scope, ['rating']));
    const comment = fieldVal(scope, ['comment']);
    if (!serviceId || !customerId) { setState('data-error', 'serviceId and customerId are required to create a review'); return; }
    if (!Number.isFinite(rating) || rating < 1 || rating > 5) { setState('data-error', 'Rating must be between 1 and 5'); return; }
    if (!comment) { setState('data-error', 'Comment is required to create a review'); return; }
    setState('data-loading', 'review'); setState('data-error', '');
    try {
      const result = await ctx.emit('CREATE_REVIEW', { serviceId: String(serviceId), customerId: String(customerId), rating: rating, comment: String(comment) });
      if (result && result.ok === false) { setState('data-error', String(result.error || 'Failed to create review')); return; }
      setState('data-review-created', 'true');
    } catch (err) { setState('data-error', String(err && err.message || err || 'Failed to create review')); }
    finally { setState('data-loading', 'false'); }
  };
  const handleUpdate = async (scope, trigger) => {
    const reviewId = fieldVal(scope, ['reviewId','review_id']) || (trigger && (trigger.getAttribute('data-review-id') || trigger.getAttribute('data-review_id') || '')) || '';
    const rating = parseRating(fieldVal(scope, ['rating']));
    const comment = fieldVal(scope, ['comment']);
    if (!reviewId) { setState('data-error', 'reviewId is required to update a review'); return; }
    if (!Number.isFinite(rating) || rating < 1 || rating > 5) { setState('data-error', 'Rating must be between 1 and 5'); return; }
    if (!comment) { setState('data-error', 'Comment is required to update a review'); return; }
    setState('data-loading', 'review'); setState('data-error', '');
    try {
      const result = await ctx.emit('UPDATE_REVIEW', { reviewId: String(reviewId), rating: rating, comment: String(comment) });
      if (result && result.ok === false) { setState('data-error', String(result.error || 'Failed to update review')); return; }
      setState('data-review-updated', 'true');
    } catch (err) { setState('data-error', String(err && err.message || err || 'Failed to update review')); }
    finally { setState('data-loading', 'false'); }
  };
  const handleDelete = async (scope, trigger) => {
    const reviewId = fieldVal(scope, ['reviewId','review_id']) || (trigger && (trigger.getAttribute('data-review-id') || trigger.getAttribute('data-review_id') || '')) || '';
    if (!reviewId) { setState('data-error', 'reviewId is required to delete a review'); return; }
    setState('data-loading', 'review'); setState('data-error', '');
    try {
      const result = await ctx.emit('DELETE_REVIEW', { reviewId: String(reviewId) });
      if (result && result.ok === false) { setState('data-error', String(result.error || 'Failed to delete review')); return; }
      setState('data-review-deleted', 'true');
    } catch (err) { setState('data-error', String(err && err.message || err || 'Failed to delete review')); }
    finally { setState('data-loading', 'false'); }
  };
  root.addEventListener('click', async (event) => {
    const target = event.target;
    if (!target || !target.closest) return;
    const delBtn = target.closest('[data-action="delete-review"],[data-delete-review]');
    if (delBtn) { event.preventDefault(); await handleDelete(closestScope(delBtn), delBtn); return; }
    const updBtn = target.closest('[data-action="update-review"],[data-update-review]');
    if (updBtn) { event.preventDefault(); await handleUpdate(closestScope(updBtn), updBtn); return; }
    const createBtn = target.closest('[data-action="create-review"],[data-create-review]');
    if (createBtn) { event.preventDefault(); await handleCreate(closestScope(createBtn), createBtn); }
  });
  root.addEventListener('submit', async (event) => {
    const form = event.target;
    if (!form || !form.getAttribute) return;
    const action = form.getAttribute('data-action') || form.getAttribute('data-review-action') || '';
    const isCreate = action === 'create-review' || form.getAttribute('data-create-review') !== null;
    const isUpdate = action === 'update-review' || form.getAttribute('data-update-review') !== null;
    const isDelete = action === 'delete-review' || form.getAttribute('data-delete-review') !== null;
    if (!isCreate && !isUpdate && !isDelete) return;
    event.preventDefault();
    if (isCreate) await handleCreate(form, form);
    else if (isUpdate) await handleUpdate(form, form);
    else await handleDelete(form, form);
  });
}
)(ctx); }
// <<< wireReviews
