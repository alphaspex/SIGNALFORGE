(function () {
  'use strict';
  var ALLOWED_PAGES = ['dashboard', 'tasks', 'run-log', 'notes', 'artifacts', 'settings'];
  var dispatchingToast = false;
  var dispatchingRefresh = false;
  var dispatchingOpenTask = false;
  var selectedTaskId = null;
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
  function unwrap(res) {
    if (!res || typeof res !== 'object') return res;
    if (Array.isArray(res.results) && res.results.length) {
      for (var i = 0; i < res.results.length; i++) { var r = res.results[i]; if (r && r.ok && typeof r.data !== 'undefined') return r.data; }
      var first = res.results[0];
      if (first && typeof first.data !== 'undefined') return first.data;
      if (first && first.error) return first;
      return res;
    }
    if (typeof res.data !== 'undefined' && (res.ok !== undefined || res.routed !== undefined)) return res.data;
    return res.data || res.result || res;
  }
  async function emitSignal(name, payload) { var t = safeTk(); if (!t || typeof t.emit !== 'function') return null; return await t.emit(name, payload || {}); }
  async function loadProfile() {
    try {
      var res = unwrap(await emitSignal('profile_ops.get_profile', {}));
      var profile = (res && res.profile) ? res.profile : res;
      if (profile && typeof profile === 'object' && (profile.name || profile.id)) { var t = safeTk(); if (t && typeof t.setState === 'function') t.setState('agent_profile', profile); applyProfile(profile); }
      else if (typeof profile === 'string' && profile) { var t2 = safeTk(); if (t2 && typeof t2.setState === 'function') t2.setState('agent_profile', profile); applyProfile(profile); }
    } catch (e) { showErrorWithRetry('Failed to load agent profile.', function () { loadProfile(); }); }
  }
  async function loadHealth() {
    try {
      var res = unwrap(await emitSignal('health_ops.get_health', {}));
      if (res && res.error) { showErrorWithRetry(String(res.error), function () { loadHealth(); }); return; }
      var status = (res && typeof res === 'object') ? (res.status || res.health_status) : res;
      if (status) { var t = safeTk(); if (t && typeof t.setState === 'function') t.setState('health_status', String(status)); applyHealth(status); }
    } catch (e) { showErrorWithRetry('Failed to load health status.', function () { loadHealth(); }); }
  }
  async function loadSettings() {
    try {
      var res = unwrap(await emitSignal('settings_ops.get_settings', {}));
      if (res && res.error) { showToast(String(res.error), 'error'); return; }
      if (res && typeof res === 'object') {
        var settings = res.settings && typeof res.settings === 'object' ? res.settings : res;
        var t = safeTk();
        if (settings.theme) { if (t && typeof t.setState === 'function') t.setState('theme', String(settings.theme)); applyTheme(settings.theme); }
        if (settings.density) { if (t && typeof t.setState === 'function') t.setState('density', String(settings.density)); applyDensity(settings.density); }
      }
    } catch (e) { showErrorWithRetry('Failed to load settings.', function () { loadSettings(); }); }
  }
  async function persistTheme(theme) {
    if (!theme) return;
    try {
      var res = unwrap(await emitSignal('settings_ops.update_settings', { theme: String(theme) }));
      if (res && res.error) { showToast(String(res.error), 'error'); return; }
    } catch (e) { showToast('Failed to save settings.', 'error'); }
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
  async function runSearch(query) {
    var q = String(query || '');
    var t = safeTk(); if (t && typeof t.setState === 'function') t.setState('global_search_query', q);
    var tb = topbar(); if (tb) tb.setAttribute('query', q);
    if (!q.trim()) { renderSearchResults(q, {}); return; }
    try {
      var res = unwrap(await emitSignal('search_ops.search', { q: q }));
      renderSearchResults(q, res || {});
    } catch (e) { showErrorWithRetry('Search failed.', function () { runSearch(q); }); }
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
  function detailOf(ev) { return (ev && ev.detail && typeof ev.detail === 'object') ? ev.detail : {}; }
  function bindSharedEvents() {
    document.addEventListener('sh-navigate', function (ev) { var d = detailOf(ev); if (d.page) navigateTo(String(d.page)); });
    document.addEventListener('sh-toast', function (ev) { if (dispatchingToast) return; var d = detailOf(ev); if (d.message) showToast(String(d.message), String(d.type || 'info')); });
    document.addEventListener('sh-theme-change', function (ev) { var d = detailOf(ev); if (!d.theme) return; var theme = String(d.theme); var t = safeTk(); if (t && typeof t.setState === 'function') t.setState('theme', theme); applyTheme(theme); persistTheme(theme); });
    document.addEventListener('sh-global-search', function (ev) { var d = detailOf(ev); runSearch(typeof d.query === 'string' ? d.query : ''); });
    document.addEventListener('sh-refresh-data', function () { handleRefresh(); });
    document.addEventListener('sh-open-new-task', function () { handleOpenNewTask(); });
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
    bindSharedEvents(); bindStateSync();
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
