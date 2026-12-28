(function () {
  'use strict';
  var ALLOWED_PAGES = ['dashboard', 'tasks', 'run-log', 'notes', 'artifacts', 'settings'];
  var dispatchingToast = false;
  var dispatchingRefresh = false;
  var dispatchingOpenTask = false;
  var selectedTaskId = null;
  var lastSearchQuery = '';
  function safeTk() { return (typeof tk !== 'undefined' && tk) ? tk : null; }
  function currentPage() {
    var t = safeTk();
    if (t && typeof t.page === 'string' && t.page) return t.page;
    var p = window.location.pathname || '';
    for (var i = 0; i < ALLOWED_PAGES.length; i++) { if (p.indexOf('/' + ALLOWED_PAGES[i] + '/') !== -1) return ALLOWED_PAGES[i]; }
    return '';
  }
  function closeMobileMenu() {
    var sidebar = document.querySelector('sh-sidebar');
    if (!sidebar) return;
    try {
      if (sidebar.hasAttribute('open')) sidebar.removeAttribute('open');
      if (sidebar.hasAttribute('data-mobile-open')) sidebar.removeAttribute('data-mobile-open');
      if (sidebar.classList) { sidebar.classList.remove('open'); sidebar.classList.remove('mobile-open'); sidebar.classList.remove('is-open'); }
    } catch (e) {}
  }
  function navigateTo(page) {
    if (ALLOWED_PAGES.indexOf(page) === -1) return;
    closeMobileMenu();
    var sidebar = document.querySelector('sh-sidebar');
    if (sidebar) sidebar.setAttribute('active-page', String(page));
    var t = safeTk();
    if (t && typeof t.navigate === 'function') { t.navigate(page); return; }
    window.location.href = '/pages/' + page + '/' + page + '.html';
  }
  function setPending(key) { try { window.sessionStorage.setItem(key, '1'); } catch (e) {} }
  function takePending(key) { try { var v = window.sessionStorage.getItem(key); if (v) window.sessionStorage.removeItem(key); return !!v; } catch (e) { return false; } }
  function el(tag, cls, text) { var n = document.createElement(tag); if (cls) n.className = cls; if (typeof text === 'string') n.textContent = text; return n; }
  function showToast(message, type) {
    if (!message) return;
    var host = document.querySelector('sh-toast-host');
    if (host && !dispatchingToast) {
      dispatchingToast = true;
      try { host.dispatchEvent(new CustomEvent('sh-toast', { detail: { message: String(message), type: String(type || 'info') }, bubbles: true, composed: true })); } catch (e) {}
      dispatchingToast = false;
      return;
    }
    var box = document.getElementById('sh-shared-toast-fallback');
    if (!box) { box = el('div'); box.id = 'sh-shared-toast-fallback'; box.setAttribute('aria-live', 'polite'); box.style.pointerEvents = 'none'; document.body.appendChild(box); }
    var item = el('div', '', String(message)); item.setAttribute('data-type', String(type || 'info')); item.style.pointerEvents = 'none';
    box.appendChild(item);
    window.setTimeout(function () { if (item.parentNode) item.parentNode.removeChild(item); }, 5000);
  }
  function showErrorWithRetry(message, retryFn) {
    var area = document.getElementById('sh-shared-status');
    if (!area) { area = el('div'); area.id = 'sh-shared-status'; area.style.pointerEvents = 'none'; document.body.appendChild(area); }
    area.textContent = '';
    var msg = el('span', '', String(message || 'Something went wrong.'));
    var retry = el('button', '', 'Retry'); retry.type = 'button'; retry.style.pointerEvents = 'auto';
    retry.addEventListener('click', function () { area.textContent = ''; if (typeof retryFn === 'function') retryFn(); });
    var dismiss = el('button', '', 'Dismiss'); dismiss.type = 'button'; dismiss.style.pointerEvents = 'auto';
    dismiss.addEventListener('click', function () { area.textContent = ''; });
    area.appendChild(msg); area.appendChild(retry); area.appendChild(dismiss);
    showToast(String(message || 'Something went wrong.'), 'error');
  }
  function topbar() { return document.querySelector('sh-topbar'); }
  function appShell() { return document.querySelector('sh-app-shell'); }
  function applyTheme(theme) { if (!theme) return; var s = appShell(); if (s) s.setAttribute('theme', String(theme)); var t = topbar(); if (t) t.setAttribute('theme', String(theme)); }
  function applyDensity(density) { if (!density) return; var s = appShell(); if (s) s.setAttribute('density', String(density)); }
  function applyProfile(profile) { if (!profile) return; var name = (typeof profile === 'string') ? profile : (profile.name || ''); var t = topbar(); if (t && name) t.setAttribute('agent-profile', String(name)); }
  function applyHealth(status) { if (!status) return; var t = topbar(); if (t) t.setAttribute('health-status', String(status)); }
  function applySelectedTask(id) { selectedTaskId = (id === undefined ? null : id); }
  function resultOf(detail) {
    if (!detail || typeof detail !== 'object') return detail;
    if (typeof detail.error !== 'undefined' && detail.error && typeof detail.result === 'undefined' && typeof detail.data === 'undefined') return detail;
    if (typeof detail.result !== 'undefined') return detail.result;
    if (Array.isArray(detail.results) && detail.results.length) {
      for (var i = 0; i < detail.results.length; i++) { var r = detail.results[i]; if (r && r.ok && typeof r.data !== 'undefined') return r.data; if (r && r.error) return r; }
      return detail.results[0];
    }
    if (typeof detail.data !== 'undefined' && (detail.ok !== undefined || detail.routed !== undefined)) return detail.data;
    return detail;
  }
  function errorMessage(detail, fallback) {
    if (!detail || typeof detail !== 'object') return fallback;
    if (detail.error) return typeof detail.error === 'string' ? detail.error : (detail.error.message || fallback);
    if (detail.result && detail.result.error) return typeof detail.result.error === 'string' ? detail.result.error : (detail.result.error.message || fallback);
    if (detail.message) return String(detail.message);
    return fallback;
  }
  function emitHealth() { document.dispatchEvent(new CustomEvent('health_ops.get_health', {detail: {}, bubbles: true, composed: true})); }
  function emitProfile() { document.dispatchEvent(new CustomEvent('profile_ops.get_profile', {detail: {}, bubbles: true, composed: true})); }
  function emitGetSettings() { document.dispatchEvent(new CustomEvent('settings_ops.get_settings', {detail: {}, bubbles: true, composed: true})); }
  function emitUpdateSettings(theme) { document.dispatchEvent(new CustomEvent('settings_ops.update_settings', {detail: {theme: String(theme)}, bubbles: true, composed: true})); }
  function emitSearch(q) { document.dispatchEvent(new CustomEvent('search_ops.search', {detail: {q: String(q)}, bubbles: true, composed: true})); }
  function loadProfile() { emitProfile(); }
  function loadHealth() { emitHealth(); }
  function loadSettings() { emitGetSettings(); }
  function persistTheme(theme) { if (!theme) return; emitUpdateSettings(theme); }
  function bindBridgeResults() {
    document.addEventListener('health_ops.get_health.result', (event) => { const detail = (event && event.detail) || {}; const res = resultOf(detail); if (res && res.error) { showErrorWithRetry(errorMessage(res, 'Failed to load health status.'), function () { loadHealth(); }); return; } const status = (res && typeof res === 'object') ? (res.status || res.health_status) : res; if (status) { const t = safeTk(); if (t && typeof t.setState === 'function') t.setState('health_status', String(status)); applyHealth(status); } });
    document.addEventListener('health_ops.get_health.error', (event) => { const detail = (event && event.detail) || {}; showErrorWithRetry(errorMessage(detail, 'Failed to load health status.'), function () { loadHealth(); }); });
    document.addEventListener('profile_ops.get_profile.result', (event) => { const detail = (event && event.detail) || {}; const res = resultOf(detail); if (res && res.error) { showErrorWithRetry(errorMessage(res, 'Failed to load agent profile.'), function () { loadProfile(); }); return; } const profile = (res && res.profile) ? res.profile : res; if (profile && typeof profile === 'object' && (profile.name || profile.id)) { const t = safeTk(); if (t && typeof t.setState === 'function') t.setState('agent_profile', profile); applyProfile(profile); } else if (typeof profile === 'string' && profile) { const t2 = safeTk(); if (t2 && typeof t2.setState === 'function') t2.setState('agent_profile', profile); applyProfile(profile); } });
    document.addEventListener('profile_ops.get_profile.error', (event) => { const detail = (event && event.detail) || {}; showErrorWithRetry(errorMessage(detail, 'Failed to load agent profile.'), function () { loadProfile(); }); });
    document.addEventListener('settings_ops.get_settings.result', (event) => { const detail = (event && event.detail) || {}; const res = resultOf(detail); if (res && res.error) { showToast(errorMessage(res, 'Failed to load settings.'), 'error'); return; } if (res && typeof res === 'object') { const settings = res.settings && typeof res.settings === 'object' ? res.settings : res; const t = safeTk(); if (settings.theme) { if (t && typeof t.setState === 'function') t.setState('theme', String(settings.theme)); applyTheme(settings.theme); } if (settings.density) { if (t && typeof t.setState === 'function') t.setState('density', String(settings.density)); applyDensity(settings.density); } } });
    document.addEventListener('settings_ops.get_settings.error', (event) => { const detail = (event && event.detail) || {}; showErrorWithRetry(errorMessage(detail, 'Failed to load settings.'), function () { loadSettings(); }); });
    document.addEventListener('settings_ops.update_settings.result', (event) => { const detail = (event && event.detail) || {}; const res = resultOf(detail); if (res && res.error) { showToast(errorMessage(res, 'Failed to save settings.'), 'error'); return; } if (res && typeof res === 'object') { const settings = res.settings && typeof res.settings === 'object' ? res.settings : res; const t = safeTk(); if (settings.theme) { if (t && typeof t.setState === 'function') t.setState('theme', String(settings.theme)); applyTheme(settings.theme); } if (settings.density) { if (t && typeof t.setState === 'function') t.setState('density', String(settings.density)); applyDensity(settings.density); } } });
    document.addEventListener('settings_ops.update_settings.error', (event) => { const detail = (event && event.detail) || {}; showToast(errorMessage(detail, 'Failed to save settings.'), 'error'); });
    document.addEventListener('search_ops.search.result', (event) => { const detail = (event && event.detail) || {}; const res = resultOf(detail); renderSearchResults(lastSearchQuery, res || {}); });
    document.addEventListener('search_ops.search.error', (event) => { const detail = (event && event.detail) || {}; const msg = errorMessage(detail, 'Search failed.'); renderSearchResults(lastSearchQuery, {error: msg}); showErrorWithRetry(msg, function () { runSearch(lastSearchQuery); }); });
  }
  function renderSearchResults(query, res) {
    var area = document.getElementById('sh-global-search-results');
    if (!area) { area = el('div'); area.id = 'sh-global-search-results'; area.setAttribute('role', 'status'); area.style.pointerEvents = 'none'; document.body.appendChild(area); }
    area.textContent = '';
    if (res && res.error) { var e1 = el('p', '', String(res.error)); area.appendChild(e1); showToast(String(res.error), 'error'); return; }
    var groups = [['tasks', res && res.tasks], ['notes', res && res.notes], ['artifacts', res && res.artifacts]];
    var total = 0;
    groups.forEach(function (g) {
      var page = g[0]; var list = g[1];
      if (!list || !list.length) return;
      var heading = el('h3', '', page); area.appendChild(heading);
      list.forEach(function (item) {
        total++;
        var label = '';
        if (typeof item === 'string') label = item;
        else if (item && typeof item === 'object') label = String(item.title || item.name || item.label || item.id || '');
        if (!label) return;
        var btn = el('button', '', label); btn.type = 'button'; btn.style.pointerEvents = 'auto';
        btn.addEventListener('click', function () { navigateTo(page); });
        area.appendChild(btn);
      });
    });
    if (!total) { area.appendChild(el('p', '', query ? 'No results for "' + query + '".' : 'No results.')); }
  }
  function runSearch(query) {
    var q = String(query || '');
    lastSearchQuery = q;
    var t = safeTk(); if (t && typeof t.setState === 'function') t.setState('global_search_query', q);
    var tb = topbar(); if (tb) tb.setAttribute('query', q);
    if (!q.trim()) { renderSearchResults(q, {}); return; }
    emitSearch(q);
  }
  function openNewTaskDialog() {
    var dlg = document.getElementById('new-task-dialog');
    if (!dlg) return false;
    try {
      if (typeof dlg.showModal === 'function' && !dlg.open) dlg.showModal();
      else if (!dlg.open) dlg.setAttribute('open', '');
    } catch (e) { try { dlg.setAttribute('open', ''); } catch (e2) {} }
    var focusable = dlg.querySelector('input, textarea, select, button');
    if (focusable && typeof focusable.focus === 'function') focusable.focus();
    return true;
  }
  function handleOpenNewTask() {
    if (dispatchingOpenTask) return;
    var page = currentPage();
    if (page === 'dashboard' || page === 'tasks') {
      if (openNewTaskDialog()) return;
      dispatchingOpenTask = true;
      try { document.dispatchEvent(new CustomEvent('sh-open-new-task', { detail: {}, bubbles: true, composed: true })); } catch (e) {}
      dispatchingOpenTask = false;
      if (openNewTaskDialog()) return;
      if (page === 'tasks') return;
    }
    setPending('sh-open-new-task');
    navigateTo('tasks');
  }
  function handleRefresh() {
    if (dispatchingRefresh) return;
    dispatchingRefresh = true;
    try { document.dispatchEvent(new CustomEvent('sh-refresh-data', { detail: {}, bubbles: true, composed: true })); } catch (e) {}
    dispatchingRefresh = false;
    loadProfile(); loadHealth(); loadSettings();
  }
  function focusGlobalSearch() {
    var tb = topbar();
    if (tb && typeof tb.focusSearch === 'function') { tb.focusSearch(); return; }
    var input = document.querySelector('sh-topbar input[type="search"], sh-topbar input, [data-global-search] input, [data-global-search]');
    if (input && typeof input.focus === 'function') { input.focus(); if (typeof input.select === 'function') { try { input.select(); } catch (e) {} } }
  }
  function isTypingTarget(node) {
    if (!node) return false;
    var tag = node.tagName || '';
    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || node.isContentEditable;
  }
  function closeDialogs() {
    var dialogs = document.querySelectorAll('dialog[open]');
    dialogs.forEach(function (d) { if (typeof d.close === 'function') d.close(); else d.removeAttribute('open'); });
  }
  function onKeydown(ev) {
    var mod = ev.ctrlKey || ev.metaKey;
    if (mod && (ev.key === 'k' || ev.key === 'K')) { ev.preventDefault(); focusGlobalSearch(); return; }
    if (mod && (ev.key === 'n' || ev.key === 'N')) { ev.preventDefault(); handleOpenNewTask(); return; }
    if (ev.key === 'Escape') { closeDialogs(); closeMobileMenu(); return; }
    if (isTypingTarget(ev.target)) return;
    if (ev.key === '/') { ev.preventDefault(); focusGlobalSearch(); return; }
    if (ev.key === 'n') { ev.preventDefault(); handleOpenNewTask(); return; }
  }
  function onDocumentClick(ev) {
    var target = ev.target;
    if (!target || typeof target.closest !== 'function') return;
    var resetEl = target.closest('[data-reset-shortcut], sh-topbar [data-reset], sh-topbar button[data-action="reset"]');
    if (resetEl) { ev.preventDefault(); setPending('sh-reset-section'); navigateTo('settings'); }
  }
  function bindSharedEvents() {
    document.addEventListener('sh-navigate', (event) => { const detail = (event && event.detail) || {}; if (detail.page) navigateTo(String(detail.page)); });
    document.addEventListener('sh-toast', (event) => { const detail = (event && event.detail) || {}; if (dispatchingToast) return; if (detail.message) showToast(String(detail.message), String(detail.type || 'info')); });
    document.addEventListener('sh-theme-change', (event) => { const detail = (event && event.detail) || {}; if (!detail.theme) return; const theme = String(detail.theme); const t = safeTk(); if (t && typeof t.setState === 'function') t.setState('theme', theme); applyTheme(theme); persistTheme(theme); });
    document.addEventListener('sh-global-search', (event) => { const detail = (event && event.detail) || {}; runSearch(typeof detail.query === 'string' ? detail.query : ''); });
    document.addEventListener('sh-refresh-data', (event) => { const detail = (event && event.detail) || {}; handleRefresh(); });
    document.addEventListener('sh-open-new-task', (event) => { const detail = (event && event.detail) || {}; handleOpenNewTask(); });
  }
  function bindStateSync() {
    var t = safeTk(); if (!t || typeof t.onState !== 'function') return;
    t.onState('theme', function (v) { applyTheme(v); });
    t.onState('density', function (v) { applyDensity(v); });
    t.onState('global_search_query', function (v) { var tb = topbar(); if (tb && typeof v === 'string') tb.setAttribute('query', v); });
    t.onState('agent_profile', function (v) { applyProfile(v); });
    t.onState('health_status', function (v) { applyHealth(v); });
    t.onState('selected_task_id', function (v) { applySelectedTask(v); });
  }
  function init() {
    bindSharedEvents(); bindBridgeResults(); bindStateSync();
    document.addEventListener('keydown', onKeydown);
    document.addEventListener('click', onDocumentClick);
    var t = safeTk();
    if (t && typeof t.getState === 'function') {
      try { applyTheme(t.getState('theme')); applyDensity(t.getState('density')); applyProfile(t.getState('agent_profile')); applyHealth(t.getState('health_status')); applySelectedTask(t.getState('selected_task_id')); var q = t.getState('global_search_query'); var tb = topbar(); if (tb && typeof q === 'string') tb.setAttribute('query', q); } catch (e) {}
    }
    loadProfile(); loadHealth(); loadSettings();
    if ((currentPage() === 'tasks' || currentPage() === 'dashboard') && takePending('sh-open-new-task')) { window.setTimeout(openNewTaskDialog, 0); }
    if (currentPage() === 'settings' && takePending('sh-reset-section')) {
      window.setTimeout(function () { var s = document.getElementById('reset-section'); if (s && typeof s.scrollIntoView === 'function') s.scrollIntoView(); }, 0);
    }
  }
  init();
})();
