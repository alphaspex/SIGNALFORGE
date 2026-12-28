(function () {
  'use strict';
  if (window.__dashboardInitialized) return;
  window.__dashboardInitialized = true;

  function byId(id) { return document.getElementById(id); }

  function getState(key) {
    try { if (typeof tk !== 'undefined' && tk && typeof tk.getState === 'function') return tk.getState(key); } catch (e) {}
    return undefined;
  }
  function setState(key, val) {
    try { if (typeof tk !== 'undefined' && tk && typeof tk.setState === 'function') tk.setState(key, val); } catch (e) {}
  }
  function emit(signal, payload) {
    try { document.dispatchEvent(new CustomEvent(signal, { detail: payload || {}, bubbles: true, composed: true })); } catch (e) {}
  }
  function toast(message, type) { emit('sh-toast', { message: String(message || ''), type: String(type || 'info') }); }

  function unwrap(payload) {
    var p = payload || {};
    if (p && typeof p === 'object' && p.detail && typeof p.detail === 'object') p = p.detail;
    var detail = (p && p.get_dashboard) || (p && p.data) || p;
    if (detail && typeof detail === 'object' && detail.detail && typeof detail.detail === 'object') detail = detail.detail;
    if (detail && typeof detail === 'object' && detail.get_dashboard) detail = detail.get_dashboard;
    return detail || {};
  }
  function errorMessage(payload, fallback) {
    var d = unwrap(payload);
    var src = payload || {};
    if (src && typeof src.error === 'string' && src.error) return src.error;
    if (d && typeof d.error === 'string' && d.error) return d.error;
    if (d && d.error && typeof d.error === 'object' && d.error.message) return String(d.error.message);
    if (src && src.message) return String(src.message);
    if (d && d.message) return String(d.message);
    return fallback || 'Something went wrong.';
  }
  function stateString(val, fields) {
    if (val === undefined || val === null) return '';
    if (typeof val === 'string') return val;
    if (typeof val === 'object') {
      for (var i = 0; i < fields.length; i++) { if (val[fields[i]] !== undefined && val[fields[i]] !== null && String(val[fields[i]])) return String(val[fields[i]]); }
    }
    return String(val);
  }
  function applyState() {
    var theme = getState('theme');
    var density = getState('density');
    var query = getState('global_search_query');
    var agentProfile = getState('agent_profile');
    var healthStatus = getState('health_status');
    var shell = document.querySelector('sh-app-shell');
    if (shell) {
      if (theme !== undefined && theme !== null && theme !== '') shell.setAttribute('theme', String(theme));
      if (density !== undefined && density !== null && density !== '') shell.setAttribute('density', String(density));
    }
    var topbar = document.querySelector('sh-topbar');
    if (topbar) {
      if (theme !== undefined && theme !== null && theme !== '') topbar.setAttribute('theme', String(theme));
      topbar.setAttribute('agent-profile', stateString(agentProfile, ['name', 'title', 'label']));
      topbar.setAttribute('health-status', stateString(healthStatus, ['status', 'health', 'state']));
      topbar.setAttribute('query', query === undefined || query === null ? '' : String(query));
    }
  }
  function hideError() { var el = byId('dashboard-error'); if (el) el.hidden = true; }
  function showError(message) {
    var el = byId('dashboard-error');
    var msg = byId('dashboard-error-message');
    if (msg) msg.textContent = String(message || 'Failed to load dashboard.');
    if (el) el.hidden = false;
    var emptyEl = byId('dashboard-empty'); if (emptyEl) emptyEl.hidden = true;
    var retry = byId('dashboard-retry'); if (retry) retry.disabled = false;
  }
  function setLoading(loading) {
    var retry = byId('dashboard-retry'); if (retry) retry.disabled = !!loading;
    if (loading) {
      var metricsEl = byId('dashboard-metrics');
      if (metricsEl) {
        var cards = metricsEl.querySelectorAll('sh-metric-card');
        cards.forEach(function (card) { card.setAttribute('value', '\u2026'); });
      }
      hideError();
      var empty = byId('dashboard-empty'); if (empty) empty.hidden = true;
    }
  }
  function reload() { setLoading(true); emit('dashboard_ops.get_dashboard', {}); }
  function openDialog() {
    var dialog = byId('new-task-dialog'); if (!dialog) return;
    try { if (!dialog.open && typeof dialog.showModal === 'function') dialog.showModal(); } catch (e) {}
    var titleEl = byId('new-task-title');
    if (titleEl && typeof titleEl.focus === 'function') { try { titleEl.focus(); } catch (e) {} }
  }
  function closeDialog() {
    var dialog = byId('new-task-dialog'); if (!dialog) return;
    try { if (dialog.open && typeof dialog.close === 'function') dialog.close(); } catch (e) {}
  }
  function resetForm() { var form = byId('new-task-form'); if (form && typeof form.reset === 'function') form.reset(); }
  function applySearchFilter(rawQuery) {
    var q = String(rawQuery === undefined || rawQuery === null ? (getState('global_search_query') || '') : rawQuery).trim().toLowerCase();
    var table = byId('dashboard-task-queue');
    if (table) table.querySelectorAll('tbody tr').forEach(function (row) { row.hidden = !q ? false : String(row.textContent || '').toLowerCase().indexOf(q) === -1; });
    var recentEl = byId('dashboard-recent-activity');
    if (recentEl) recentEl.querySelectorAll('li').forEach(function (li) { li.hidden = !q ? false : String(li.textContent || '').toLowerCase().indexOf(q) === -1; });
  }
  function metricValue(key, value) {
    if (value === undefined || value === null) return '0';
    if (key === 'storage' && value && typeof value === 'object') {
      var fields = ['total', 'size', 'value', 'used', 'usage'];
      for (var i = 0; i < fields.length; i++) { if (value[fields[i]] !== undefined && value[fields[i]] !== null) return String(value[fields[i]]); }
      try { return String(JSON.stringify(value)); } catch (e) { return String(value); }
    }
    if (value && typeof value === 'object') {
      var f2 = ['total', 'size', 'value', 'used', 'usage', 'count'];
      for (var j = 0; j < f2.length; j++) { if (value[f2[j]] !== undefined && value[f2[j]] !== null) return String(value[f2[j]]); }
      try { return String(JSON.stringify(value)); } catch (e2) { return String(value); }
    }
    return String(value);
  }
  function render(payload) {
    var detail = unwrap(payload);
    if (!detail || typeof detail !== 'object') detail = {};
    var metrics = detail.metrics || detail.counts || detail;
    if (!metrics || typeof metrics !== 'object') metrics = {};
    var queue = detail.task_queue || detail.recent_tasks || detail.tasks || detail.items || [];
    if (!Array.isArray(queue)) queue = [];
    var activity = detail.recent_activity || detail.recent_run_events || detail.run_events || detail.activity || [];
    if (!Array.isArray(activity)) activity = [];
    var defs = [
      { key: 'open', aliases: ['open', 'open_tasks'], label: 'Open tasks', title: 'Open tasks', page: 'tasks' },
      { key: 'in_progress', aliases: ['in_progress'], label: 'In progress', title: 'In progress', page: 'tasks' },
      { key: 'blocked', aliases: ['blocked'], label: 'Blocked', title: 'Blocked', page: 'tasks' },
      { key: 'done', aliases: ['done'], label: 'Done', title: 'Done', page: 'tasks' },
      { key: 'completed_today', aliases: ['completed_today'], label: 'Completed today', title: 'Completed today', page: 'tasks' },
      { key: 'recent', aliases: ['recent', 'recent_run_events'], label: 'Recent run events', title: 'Recent run events', page: 'run-log' },
      { key: 'storage', aliases: ['storage'], label: 'Storage usage', title: 'Storage usage', page: 'tasks' }
    ];
    function lookup(def) {
      for (var i = 0; i < def.aliases.length; i++) {
        var a = def.aliases[i];
        if (metrics && metrics[a] !== undefined && metrics[a] !== null) return { present: true, value: metrics[a] };
        if (detail && detail[a] !== undefined && detail[a] !== null) return { present: true, value: detail[a] };
      }
      return { present: false, value: undefined };
    }
    var hasMetrics = false;
    defs.forEach(function (d) { if (lookup(d).present) hasMetrics = true; });
    var metricsEl = byId('dashboard-metrics');
    if (metricsEl) {
      var existing = metricsEl.querySelectorAll('sh-metric-card');
      if (!existing.length) {
        defs.forEach(function (def) {
          var found = lookup(def);
          var card = document.createElement('sh-metric-card');
          card.setAttribute('label', def.label);
          card.setAttribute('title', def.title);
          card.setAttribute('value', found.present ? metricValue(def.key, found.value) : '0');
          card.setAttribute('page', def.page);
          metricsEl.appendChild(card);
        });
      } else {
        defs.forEach(function (def, idx) {
          var found = lookup(def);
          if (!found.present) return;
          var card = null;
          for (var i = 0; i < existing.length; i++) {
            var c = existing[i];
            if (c.getAttribute('title') === def.title || c.getAttribute('label') === def.label) { card = c; break; }
          }
          if (!card) card = existing[idx] || null;
          if (!card) return;
          card.setAttribute('label', def.label);
          card.setAttribute('title', def.title);
          card.setAttribute('value', metricValue(def.key, found.value));
          card.setAttribute('page', def.page);
        });
      }
    }
    var table = byId('dashboard-task-queue');
    var tbody = table ? table.querySelector('tbody') : null;
    if (tbody) {
      tbody.textContent = '';
      queue.forEach(function (item) {
        var it = item || {};
        var tr = document.createElement('tr');
        var values = [String(it.title || ''), String(it.status || ''), String(it.priority || ''), String(it.updated_at || '')];
        values.forEach(function (v) { var td = document.createElement('td'); td.textContent = v; tr.appendChild(td); });
        tbody.appendChild(tr);
      });
    }
    var recentEl = byId('dashboard-recent-activity');
    if (recentEl) {
      recentEl.textContent = '';
      activity.forEach(function (item) {
        var it = item || {};
        var parts = [];
        if (typeof it === 'string') parts.push(it);
        else {
          var main = it.content || it.type || '';
          if (main) parts.push(String(main));
          if (it.created_at) parts.push(String(it.created_at));
          if (it.task_id !== undefined && it.task_id !== null && it.task_id !== '') parts.push(String(it.task_id));
          if (!parts.length) { try { parts.push(String(JSON.stringify(it))); } catch (e) { parts.push(String(it)); } }
        }
        var li = document.createElement('li');
        li.textContent = parts.join(' \u2014 ');
        recentEl.appendChild(li);
      });
    }
    var isEmpty = !queue.length && !activity.length && !hasMetrics;
    var emptyEl = byId('dashboard-empty'); if (emptyEl) emptyEl.hidden = !isEmpty;
    hideError();
    var retry = byId('dashboard-retry'); if (retry) retry.disabled = false;
    applySearchFilter();
  }

  var quickNewTask = byId('quick-new-task');
  if (quickNewTask) quickNewTask.addEventListener('click', function () { openDialog(); });
  var quickNewNote = byId('quick-new-note');
  if (quickNewNote) quickNewNote.addEventListener('click', function () { emit('note_write_ops.create_note', { title: 'Untitled note' }); });
  var quickExport = byId('quick-export');
  if (quickExport) quickExport.addEventListener('click', function () { quickExport.disabled = true; emit('export_ops.export_all', {}); });
  var retryBtn = byId('dashboard-retry');
  if (retryBtn) retryBtn.addEventListener('click', function () { reload(); });
  var dismissBtn = byId('dashboard-dismiss');
  if (dismissBtn) dismissBtn.addEventListener('click', function () { hideError(); });
  var cancelBtn = byId('new-task-cancel');
  if (cancelBtn) cancelBtn.addEventListener('click', function () { closeDialog(); resetForm(); });
  var submitBtn = byId('new-task-submit');
  if (submitBtn) { /* submit handled by new-task-form submit listener */ }
  var formEl = byId('new-task-form');
  if (formEl) formEl.addEventListener('submit', function (event) {
    if (event && typeof event.preventDefault === 'function') event.preventDefault();
    var titleEl = byId('new-task-title');
    var descEl = byId('new-task-description');
    var statusEl = byId('new-task-status');
    var priorityEl = byId('new-task-priority');
    var title = titleEl ? String(titleEl.value || '').trim() : '';
    if (!title) { toast('Title is required', 'error'); if (titleEl && typeof titleEl.focus === 'function') titleEl.focus(); return; }
    var payload = { title: title };
    var description = descEl ? String(descEl.value || '').trim() : '';
    if (description) payload.description = description;
    var status = statusEl ? String(statusEl.value || '').trim() : '';
    var allowedStatus = ['backlog', 'queued', 'in_progress', 'blocked', 'done', 'cancelled'];
    if (status && allowedStatus.indexOf(status) !== -1) payload.status = status;
    var priority = priorityEl ? String(priorityEl.value || '').trim() : '';
    var allowedPriority = ['low', 'medium', 'high', 'urgent'];
    if (priority && allowedPriority.indexOf(priority) !== -1) payload.priority = priority;
    emit('task_create_ops.create_task', payload);
  });

  document.addEventListener('dashboard_ops.get_dashboard.result', function (event) { render((event && event.detail) || {}); });
  document.addEventListener('dashboard_ops.get_dashboard.error', function (event) { setLoading(false); showError(errorMessage((event && event.detail) || {}, 'Failed to load dashboard.')); });
  document.addEventListener('task_create_ops.create_task.result', function (event) { closeDialog(); resetForm(); toast('Task created', 'success'); emit('dashboard_ops.get_dashboard', {}); });
  document.addEventListener('task_create_ops.create_task.error', function (event) { toast(errorMessage((event && event.detail) || {}, 'Failed to create task.'), 'error'); });
  document.addEventListener('note_write_ops.create_note.result', function (event) { toast('Note created', 'success'); emit('sh-navigate', { page: 'notes' }); });
  document.addEventListener('note_write_ops.create_note.error', function (event) { toast(errorMessage((event && event.detail) || {}, 'Failed to create note.'), 'error'); });
  document.addEventListener('export_ops.export_all.result', function (event) {
    var btn = byId('quick-export'); if (btn) btn.disabled = false;
    var payload = (event && event.detail) || {};
    try {
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url; a.download = 'export.json';
      document.body.appendChild(a); a.click(); a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {}
    toast('Export downloaded', 'success');
  });
  document.addEventListener('export_ops.export_all.error', function (event) { var btn = byId('quick-export'); if (btn) btn.disabled = false; toast(errorMessage((event && event.detail) || {}, 'Export failed.'), 'error'); });
  document.addEventListener('sh-global-search', function (event) {
    var payload = (event && event.detail) || {};
    var d = unwrap(payload);
    var query = d && d.query !== undefined ? String(d.query) : (payload.query !== undefined ? String(payload.query) : '');
    setState('global_search_query', query);
    applyState();
    var topbar = document.querySelector('sh-topbar'); if (topbar) topbar.setAttribute('query', query);
    applySearchFilter(query);
  });
  document.addEventListener('sh-open-new-task', function (event) { openDialog(); });
  document.addEventListener('sh-refresh-data', function (event) { applyState(); reload(); });
  document.addEventListener('sh-theme-change', function (event) {
    var payload = (event && event.detail) || {};
    var d = unwrap(payload);
    var theme = d && d.theme ? String(d.theme) : '';
    if (theme) setState('theme', theme);
    applyState();
  });

  applyState();
  reload();
})();
