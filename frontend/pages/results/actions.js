(function () {
  'use strict';

  function $(id) { return document.getElementById(id); }
  function on(eventName, handler) {
    if (tk && typeof tk.on === 'function') tk.on(eventName, handler);
    else if (tk && typeof tk.listen === 'function') tk.listen(eventName, handler);
  }
  function emit(signal, payload) {
    if (tk && typeof tk.emit === 'function') return tk.emit(signal, payload);
    return Promise.resolve();
  }
  function getState(key) { try { return tk.getState(key); } catch (e) { return null; } }
  function setState(key, val) { try { if (val !== undefined && val !== null && val !== '') tk.setState(key, val); } catch (e) {} }

  var toastEl = $('results-toast');
  var statusEl = $('results-status');
  var winnersList = $('winners-list');
  var totalsSummary = $('totals-summary');
  var budgetsList = $('budgets-list');
  var rejectedList = $('rejected-list');
  var finalizationSummary = $('finalization-summary');
  var auditList = $('audit-list');
  var exportFormat = $('export-format');
  var exportBtn = $('export-btn');
  var exportOutput = $('export-output');
  var copyBtn = $('copy-export-btn');
  var downloadBtn = $('download-export-btn');
  var finalizeBtn = $('finalize-btn');

  var headerEl = document.querySelector('sh-header');
  var bannerEl = document.querySelector('sh-phase-banner');
  var countdownEl = document.querySelector('sh-countdown');

  var currentRole = getState('role') || null;
  var auditRequested = false;
  var finalizePending = false;
  var exportPending = false;
  var lastExport = { content_type: null, format: null };
  var latestFinalization = null;

  function isPrivileged() { return currentRole === 'owner' || currentRole === 'moderator'; }

  function sectionOf(el) {
    if (!el) return null;
    if (typeof el.closest === 'function') return el.closest('section');
    var p = el.parentElement;
    while (p && p.tagName !== 'SECTION') p = p.parentElement;
    return p;
  }

  function setStatus(text) { if (statusEl) statusEl.textContent = text || ''; }

  function showToast(message, type) {
    if (toastEl) {
      try { toastEl.setAttribute('message', message || ''); } catch (e) {}
      try { toastEl.setAttribute('type', type || ''); } catch (e) {}
      toastEl.textContent = message || '';
    }
  }

  function setLoading(btn, loading) {
    if (!btn) return;
    try {
      if (loading) { btn.setAttribute('disabled', ''); btn.setAttribute('loading', ''); }
      else { btn.removeAttribute('disabled'); btn.removeAttribute('loading'); }
    } catch (e) {}
    try { btn.disabled = !!loading; } catch (e) {}
  }
  function setDisabled(btn, disabled) {
    if (!btn) return;
    try { if (disabled) btn.setAttribute('disabled', ''); else btn.removeAttribute('disabled'); } catch (e) {}
    try { btn.disabled = !!disabled; } catch (e) {}
  }

  function applyRoleGating() {
    var priv = isPrivileged();
    var auditSection = sectionOf(auditList);
    var exportSection = sectionOf(exportBtn) || sectionOf(exportOutput);
    var finalizeSection = sectionOf(finalizeBtn);
    if (auditSection) { auditSection.hidden = !priv; auditSection.style.display = priv ? '' : 'none'; }
    if (exportSection) { exportSection.hidden = !priv; exportSection.style.display = priv ? '' : 'none'; }
    if (finalizeBtn) {
      var showFinalize = priv && !latestFinalization;
      finalizeBtn.style.display = showFinalize ? '' : 'none';
      if (finalizeSection) { finalizeSection.hidden = !showFinalize; finalizeSection.style.display = showFinalize ? '' : 'none'; }
      if (!priv) { finalizeBtn.style.display = 'none'; }
    }
    return priv;
  }

  function updateRoleFromPayload(payload) {
    if (!payload || typeof payload !== 'object') return;
    var role = null;
    if (payload.participant && typeof payload.participant === 'object' && payload.participant.role) role = payload.participant.role;
    else if (payload.role) role = payload.role;
    else if (payload.room && typeof payload.room === 'object' && payload.room.role) role = payload.room.role;
    if (role) { currentRole = role; setState('role', role); }
  }

  function applyHeader(payload) {
    var room = (payload && payload.room && typeof payload.room === 'object') ? payload.room : {};
    var title = room.title || room.name || '';
    var joinCode = room.join_code || getState('join_code') || '';
    var phase = room.phase || getState('phase') || '';
    var expiresAt = room.expires_at || getState('expires_at') || '';
    if (headerEl) {
      if (title) { try { headerEl.setAttribute('room-title', title); } catch (e) {} }
      if (joinCode) { try { headerEl.setAttribute('join-code', joinCode); } catch (e) {} }
    }
    if (bannerEl && phase) { try { bannerEl.setAttribute('phase', phase); } catch (e) {} }
    if (countdownEl && expiresAt) { try { countdownEl.setAttribute('expires-at', expiresAt); } catch (e) {} }
    if (room.phase) setState('phase', room.phase);
    if (room.expires_at) setState('expires_at', room.expires_at);
    if (room.join_code) setState('join_code', room.join_code);
  }

  function clearList(listEl) { if (listEl) { while (listEl.firstChild) listEl.removeChild(listEl.firstChild); } }
  function addListItem(listEl, text) {
    if (!listEl) return;
    var li = document.createElement('li');
    li.textContent = text;
    listEl.appendChild(li);
  }
  function emptyList(listEl) { clearList(listEl); addListItem(listEl, 'No data returned by server.'); }

  function entryText(entry, preferredKeys) {
    if (entry === null || entry === undefined) return '';
    if (typeof entry === 'string') return entry;
    if (typeof entry !== 'object') return String(entry);
    var parts = [];
    var keys = preferredKeys || [];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (entry[k] !== undefined && entry[k] !== null && entry[k] !== '') parts.push(String(entry[k]));
    }
    if (parts.length) return parts.join(' — ');
    try { return JSON.stringify(entry); } catch (e) { return String(entry); }
  }

  function renderArray(listEl, arr, preferredKeys) {
    if (!listEl) return;
    if (!Array.isArray(arr) || arr.length === 0) { emptyList(listEl); return; }
    clearList(listEl);
    arr.forEach(function (entry) { addListItem(listEl, entryText(entry, preferredKeys)); });
  }

  function renderSummary(el, value) {
    if (!el) return;
    if (value === undefined || value === null || value === '') { el.textContent = 'No data returned by server.'; return; }
    if (typeof value === 'object') { try { el.textContent = JSON.stringify(value, null, 2); } catch (e) { el.textContent = String(value); } }
    else el.textContent = String(value);
  }

  function renderPayload(payload) {
    if (!payload || typeof payload !== 'object') payload = {};
    updateRoleFromPayload(payload);
    applyHeader(payload);
    var finalization = payload.finalization;
    if (finalization !== undefined) latestFinalization = finalization || null;
    var auditSummary = payload.audit_summary;
    var winners = null;
    if (finalization && Array.isArray(finalization.winners)) winners = finalization.winners;
    if (winners && winners.length) renderArray(winnersList, winners, ['title', 'name', 'id', 'winner', 'highest_bidder', 'winner_id', 'participant_id', 'display_name']);
    else if (Array.isArray(payload.items) && payload.items.length) renderArray(winnersList, payload.items, ['title', 'name', 'id', 'winner', 'highest_bidder', 'winner_id', 'participant_id', 'display_name']);
    else emptyList(winnersList);
    var totals = null;
    if (finalization && typeof finalization === 'object') totals = finalization.totals || finalization.summary || null;
    if (!totals) totals = auditSummary || null;
    renderSummary(totalsSummary, totals);
    var budgets = null;
    if (finalization && typeof finalization === 'object') budgets = finalization.budgets || finalization.remaining_budgets || null;
    if (!budgets) budgets = payload.participants || null;
    if (Array.isArray(budgets) && budgets.length) renderArray(budgetsList, budgets, ['display_name', 'id', 'participant_id', 'remaining_budget', 'budget']);
    else if (budgets && typeof budgets === 'object') renderSummary(budgetsList, budgets);
    else emptyList(budgetsList);
    if (budgetsList && budgets && typeof budgets === 'object' && !Array.isArray(budgets)) {
      clearList(budgetsList); addListItem(budgetsList, entryText(budgets, []));
    }
    var rejected = null;
    if (finalization && typeof finalization === 'object') rejected = finalization.rejected || finalization.rejected_items || null;
    if (Array.isArray(rejected) && rejected.length) renderArray(rejectedList, rejected, ['title', 'name', 'id', 'status', 'rejected']);
    else if (Array.isArray(payload.items) && payload.items.length) {
      var filtered = payload.items.filter(function (entry) {
        if (!entry || typeof entry !== 'object') return false;
        if ('rejected' in entry) return !!entry.rejected;
        if ('status' in entry) return String(entry.status).toLowerCase().indexOf('reject') !== -1;
        return false;
      });
      if (filtered.length) renderArray(rejectedList, filtered, ['title', 'name', 'id', 'status', 'rejected']);
      else emptyList(rejectedList);
    } else emptyList(rejectedList);
    if (finalizationSummary) {
      if (!finalization) finalizationSummary.textContent = 'Not finalized';
      else if (typeof finalization === 'object') { try { finalizationSummary.textContent = JSON.stringify(finalization, null, 2); } catch (e) { finalizationSummary.textContent = String(finalization); } }
      else finalizationSummary.textContent = String(finalization);
    }
    if (Array.isArray(payload.events) && payload.events.length) {
      clearList(auditList);
      payload.events.forEach(function (ev) { addListItem(auditList, entryText(ev, [])); });
    } else if (Array.isArray(payload.audit) && payload.audit.length) {
      clearList(auditList);
      payload.audit.forEach(function (ev) { addListItem(auditList, entryText(ev, [])); });
    } else emptyList(auditList);
    applyRoleGating();
  }

  function resetLoadings() {
    exportPending = false; finalizePending = false;
    setLoading(exportBtn, false);
    if (finalizeBtn && !latestFinalization) setLoading(finalizeBtn, false);
  }

  on('results:state-loaded', function (payload) {
    renderPayload(payload || {});
    setStatus('');
    if (isPrivileged() && !auditRequested) { auditRequested = true; emit('results:list-audit', {}); }
  });

  on('results:finalize-loaded', function (payload) {
    finalizePending = false;
    renderPayload(payload || {});
    setStatus('');
    if (latestFinalization) { if (finalizeBtn) { finalizeBtn.style.display = 'none'; setDisabled(finalizeBtn, true); } }
    else setLoading(finalizeBtn, false);
    applyRoleGating();
  });

  on('results:audit-loaded', function (payload) {
    renderPayload(payload || {});
    setStatus('');
  });

  on('results:export-loaded', function (payload) {
    exportPending = false;
    payload = payload || {};
    updateRoleFromPayload(payload);
    applyHeader(payload);
    if (payload.finalization !== undefined) latestFinalization = payload.finalization || null;
    if (payload.room || payload.participants || payload.items || payload.finalization) renderPayload(payload);
    var out = '';
    if (typeof payload.body === 'string') out = payload.body;
    else if (typeof payload.text === 'string') out = payload.text;
    else { try { out = JSON.stringify(payload, null, 2); } catch (e) { out = String(payload); } }
    if (exportOutput) exportOutput.value = out;
    lastExport = { content_type: payload.content_type || null, format: payload.format || (exportFormat ? exportFormat.value : null) };
    setDisabled(copyBtn, false);
    setDisabled(downloadBtn, false);
    setLoading(exportBtn, false);
    setStatus('');
    applyRoleGating();
  });

  on('results:error', function (payload) {
    var message = (payload && payload.message) ? String(payload.message) : 'An error occurred.';
    setStatus(message);
    showToast(message, 'error');
    resetLoadings();
  });

  if (exportBtn) exportBtn.addEventListener('click', function () {
    if (exportPending || !isPrivileged()) return;
    var format = exportFormat ? exportFormat.value : 'json';
    if (format !== 'json' && format !== 'text') format = 'json';
    exportPending = true;
    setLoading(exportBtn, true);
    setStatus('Loading…');
    emit('results:export', { format: format });
  });

  if (copyBtn) copyBtn.addEventListener('click', function () {
    var text = exportOutput ? exportOutput.value : '';
    if (navigator && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      navigator.clipboard.writeText(text).then(function () { showToast('Copied to clipboard.', 'success'); }).catch(function () { showToast('Failed to copy export.', 'error'); });
    } else showToast('Clipboard unavailable.', 'error');
  });

  if (downloadBtn) downloadBtn.addEventListener('click', function () {
    var text = exportOutput ? exportOutput.value : '';
    var type = lastExport.content_type || 'text/plain';
    var format = lastExport.format || (exportFormat ? exportFormat.value : 'json');
    try {
      var blob = new Blob([text], { type: type });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = 'results-export.' + (format === 'json' ? 'json' : 'txt');
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch (e) { showToast('Failed to download export.', 'error'); }
  });

  if (finalizeBtn) finalizeBtn.addEventListener('click', function () {
    if (finalizePending || !isPrivileged() || latestFinalization) return;
    finalizePending = true;
    setLoading(finalizeBtn, true);
    setStatus('Loading…');
    emit('results:finalize', {});
  });

  emptyList(winnersList); emptyList(budgetsList); emptyList(rejectedList); emptyList(auditList);
  if (totalsSummary) totalsSummary.textContent = 'No data returned by server.';
  if (finalizationSummary) finalizationSummary.textContent = 'Not finalized';
  applyRoleGating();

  var room_id = getState('room_id');
  var session_token = getState('session_token');
  if (!room_id || !session_token) { window.location.href = '../home/home.html'; return; }
  setStatus('Loading…');
  emit('results:load', {});
})();
