(function () {
  'use strict';

  function byId(id) {
    return document.getElementById(id);
  }

  function dataOf(payload) {
    if (payload && typeof payload === 'object' && 'detail' in payload && payload.detail && typeof payload.detail === 'object') {
      var d = payload.detail;
      if ('get_dashboard' in d || 'error' in d || 'task' in d || 'note' in d || 'theme' in d || 'query' in d || 'exported_at' in d || 'version' in d || 'status_code' in d) {
        return d;
      }
    }
    return payload || {};
  }

  function listen(name, handler) {
    document.addEventListener(name, function (event) {
      var payload = (event && event.detail) || {};
      handler(payload);
    });
  }

  function getState(key) {
    try {
      if (tk && typeof tk.getState === 'function') return tk.getState(key);
    } catch (e) {}
    return undefined;
  }

  function setState(key, val) {
    try {
      if (tk && typeof tk.setState === 'function') tk.setState(key, val);
    } catch (e) {}
  }

  function emit(signal, payload) {
    try {
      document.dispatchEvent(new CustomEvent(signal, { detail: payload || {}, bubbles: true, composed: true }));
    } catch (e) {}
  }

  function toast(message, type) {
    emit('sh-toast', { message: String(message || ''), type: String(type || 'info') });
  }

  function errorMessage(payload, fallback) {
    var d = dataOf(payload);
    if (d && typeof d.error === 'string' && d.error) return d.error;
    if (d && typeof d.message === 'string' && d.message) return d.message;
    if (d && d.error && typeof d.error === 'object' && d.error.message) return String(d.error.message);
    return fallback || 'Something went wrong.';
  }

  function stateString(val, fields) {
    if (val === undefined || val === null) return '';
    if (typeof val === 'string') return val;
    if (typeof val === 'object') {
      for (var i = 0; i < fields.length; i++) {
        if (val[fields[i]] !== undefined && val[fields[i]] !== null && String(val[fields[i]])) return String(val[fields[i]]);
      }
    }
    return String(val);
  }

  function applyState() {
    var theme = getState('theme') || 'system';
    var density = getState('density') || 'comfortable';
    var agentProfile = getState('agent_profile');
    var healthStatus = getState('health_status');
    var query = getState('global_search_query') || '';
    var shell = document.querySelector('sh-app-shell');
    if (shell) {
      shell.setAttribute('theme', String(theme));
      shell.setAttribute('density', String(density));
    }
    var topbar = document.querySelector('sh-topbar');
    if (topbar) {
      topbar.setAttribute('theme', String(theme));
      topbar.setAttribute('agent-profile', stateString(agentProfile, ['name', 'title', 'label']));
      topbar.setAttribute('health-status', stateString(healthStatus, ['status', 'health', 'state']));
      topbar.setAttribute('query', String(query));
    }
  }

  function hideError() {
    var el = byId('dashboard-error');
    if (el) el.hidden = true;
  }

  function showError(message) {
    var el = byId('dashboard-error');
    var msg = byId('dashboard-error-message');
    if (msg) msg.textContent = String(message || 'Failed to load dashboard.');
    if (el) el.hidden = false;
    var emptyEl = byId('dashboard-empty');
    if (emptyEl) emptyEl.hidden = true;
    var retry = byId('dashboard-retry');
    if (retry) retry.disabled = false;
  }

  function setLoading(loading) {
    var retry = byId('dashboard-retry');
    if (retry) retry.disabled = !!loading;
    if (loading) {
      var metricsEl = byId('dashboard-metrics');
      if (metricsEl) {
        var cards = metricsEl.querySelectorAll('sh-metric-card[data-metric]');
        cards.forEach(function (card) { card.setAttribute('value', '\u2026'); });
      }
      hideError();
      var empty = byId('dashboard-empty');
      if (empty) empty.hidden = true;
    }
  }

  function openDialog() {
    var dialog = byId('new-task-dialog');
    if (!dialog) return;
    try {
      if (!dialog.open && typeof dialog.showModal === 'function') dialog.showModal();
    } catch (e) {}
    var titleEl = byId('new-task-title');
    if (titleEl && typeof titleEl.focus === 'function') {
      try { titleEl.focus(); } catch (e) {}
    }
  }

  function closeDialog() {
    var dialog = byId('new-task-dialog');
    if (!dialog) return;
    try {
      if (dialog.open && typeof dialog.close === 'function') dialog.close();
    } catch (e) {}
  }

  function reload() {
    setLoading(true);
    emit('dashboard_ops.get_dashboard', {});
  }

  function applySearchFilter(rawQuery) {
    var q = String(rawQuery === undefined || rawQuery === null ? (getState('global_search_query') || '') : rawQuery).trim().toLowerCase();
    var table = byId('dashboard-task-queue');
    if (table) {
      var rows = table.querySelectorAll('tbody tr');
      rows.forEach(function (row) {
        if (!q) { row.hidden = false; return; }
        row.hidden = String(row.textContent || '').toLowerCase().indexOf(q) === -1;
      });
    }
    var recentEl = byId('dashboard-recent-activity');
    if (recentEl) {
      var items = recentEl.querySelectorAll('li');
      if (items && items.length) {
        items.forEach(function (li) {
          if (!q) { li.hidden = false; return; }
          li.hidden = String(li.textContent || '').toLowerCase().indexOf(q) === -1;
        });
      } else if (!q) {
        recentEl.hidden = false;
      } else if (recentEl.textContent) {
        recentEl.hidden = String(recentEl.textContent).toLowerCase().indexOf(q) === -1;
      }
    }
  }

  function metricValue(key, value) {
    if (value === undefined || value === null) return '0';
    if (key === 'storage' && value && typeof value === 'object') {
      var fields = ['total', 'size', 'value', 'used', 'usage'];
      for (var i = 0; i < fields.length; i++) {
        if (value[fields[i]] !== undefined && value[fields[i]] !== null) return String(value[fields[i]]);
      }
      try { return String(JSON.stringify(value)); } catch (e) { return String(value); }
    }
    return String(value);
  }

  function isZeroMetric(value) {
    if (value === undefined || value === null) return true;
    if (typeof value === 'object') {
      var fields = ['total', 'size', 'value', 'used', 'usage'];
      for (var i = 0; i < fields.length; i++) {
        if (value[fields[i]] !== undefined && value[fields[i]] !== null) return String(value[fields[i]]) === '0';
      }
      return false;
    }
    return String(value) === '0' || String(value) === '';
  }

  function render(payload) {
    var d = (payload && typeof payload === 'object' && !Array.isArray(payload)) ? payload : {};
    function isPlain(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
    var dashKeys = ['metrics','open_tasks','open','in_progress','blocked','completed_today','recent','recent_run_events','storage','tasks','task_queue','recent_activity','activity','items'];
    function hasDash(v) { if (!isPlain(v)) return false; for (var i = 0; i < dashKeys.length; i++) { if (dashKeys[i] in v) return true; } return false; }
    var candidates = [d.get_dashboard, d.data, d.result, d.detail, d];
    var dash = null;
    for (var ci = 0; ci < candidates.length; ci++) { if (hasDash(candidates[ci])) { dash = candidates[ci]; break; } }
    if (!dash) dash = isPlain(d.get_dashboard) ? d.get_dashboard : d;
    if (isPlain(dash) && isPlain(dash.get_dashboard)) dash = dash.get_dashboard;
    if (!isPlain(dash)) dash = {};
    var metrics = isPlain(dash.metrics) ? dash.metrics : dash;
    function firstDefined() { for (var i = 0; i < arguments.length; i++) { if (arguments[i] !== undefined && arguments[i] !== null) return arguments[i]; } return undefined; }
    var metricMap = {
      open: firstDefined(metrics.open, metrics.open_tasks, dash.open_tasks, dash.open),
      in_progress: firstDefined(metrics.in_progress, dash.in_progress),
      blocked: firstDefined(metrics.blocked, dash.blocked),
      completed_today: firstDefined(metrics.completed_today, dash.completed_today),
      recent: firstDefined(metrics.recent, metrics.recent_run_events, dash.recent_run_events, dash.recent),
      storage: firstDefined(metrics.storage, dash.storage)
    };
    var metricsEl = byId('dashboard-metrics');
    if (metricsEl) {
      var cards = metricsEl.querySelectorAll('sh-metric-card[data-metric]');
      cards.forEach(function (card) {
        var key = card.getAttribute('data-metric');
        if (key) card.setAttribute('value', metricValue(key, metricMap[key]));
      });
    }
    function looksLikeTasks(arr) { if (!Array.isArray(arr) || !arr.length) return false; for (var i = 0; i < arr.length; i++) { var it = arr[i]; if (!isPlain(it)) return false; if ('title' in it || 'name' in it || 'status' in it || 'priority' in it) return true; } return false; }
    function firstArray(list) { for (var i = 0; i < list.length; i++) { if (Array.isArray(list[i])) return list[i]; } return null; }
    var taskQueue = null;
    var usedItemsForTasks = false;
    var taskCandidates = [dash.task_queue, dash.tasks, dash.taskQueue];
    taskQueue = firstArray(taskCandidates);
    if (!taskQueue && Array.isArray(dash.items) && (looksLikeTasks(dash.items) || !dash.items.length)) { taskQueue = dash.items; usedItemsForTasks = true; }
    if (!taskQueue) taskQueue = [];
    var table = byId('dashboard-task-queue');
    var tbody = table ? table.querySelector('tbody') : null;
    if (tbody) {
      tbody.textContent = '';
      taskQueue.forEach(function (item) {
        var it = item || {};
        var tr = document.createElement('tr');
        var values = [String(it.title || it.name || ''), String(it.status || ''), String(it.priority || ''), String(it.updated_at || it.updated || it.created_at || '')];
        values.forEach(function (v) { var td = document.createElement('td'); td.textContent = v; tr.appendChild(td); });
        tbody.appendChild(tr);
      });
    }
    var activity = null;
    var activityCandidates = [dash.recent_activity, dash.recentActivity, dash.activity, dash.recent_run_events];
    activity = firstArray(activityCandidates);
    if (!activity && !usedItemsForTasks && Array.isArray(dash.items)) activity = dash.items;
    if (!activity) activity = [];
    var recentEl = byId('dashboard-recent-activity');
    if (recentEl) {
      recentEl.textContent = '';
      recentEl.hidden = false;
      if (activity.length) {
        var ul = document.createElement('ul');
        activity.forEach(function (item) {
          var it = item || {};
          var text = '';
          if (typeof it === 'string') { text = it; } else { text = String(it.content || it.title || it.message || it.type || it.description || ''); if (!text) { try { text = JSON.stringify(it); } catch (e) { text = String(it); } } var when = it.created_at || it.updated_at || it.updated || ''; if (when) text = text ? text + ' \u2014 ' + String(when) : String(when); }
          var li = document.createElement('li'); li.textContent = text; ul.appendChild(li);
        });
        recentEl.appendChild(ul);
      }
    }
    var hasTasks = taskQueue.length > 0;
    var hasActivity = activity.length > 0;
    var metricKeys = ['open_tasks','open','in_progress','blocked','completed_today','recent_run_events','storage','recent'];
    var hasMetrics = false;
    if (isPlain(dash.metrics) && Object.keys(dash.metrics).length > 0) hasMetrics = true;
    if (!hasMetrics) { for (var mi = 0; mi < metricKeys.length; mi++) { if (metricKeys[mi] in dash || (isPlain(metrics) && metricKeys[mi] in metrics)) { hasMetrics = true; break; } } }
    var excluded = { status_code: true, status: true, error: true, metrics: true, task_queue: true, tasks: true, taskQueue: true, recent_activity: true, recentActivity: true, activity: true, items: true };
    var hasMeaningful = false;
    var dashKeyList = Object.keys(dash);
    for (var ki = 0; ki < dashKeyList.length; ki++) { var k = dashKeyList[ki]; if (!excluded[k] && dash[k] !== undefined && dash[k] !== null) { hasMeaningful = true; break; } }
    var isEmptyData = !hasMetrics && !hasTasks && !hasActivity && !hasMeaningful;
    var emptyEl = byId('dashboard-empty');
    if (emptyEl) { emptyEl.hidden = !isEmptyData; }
    hideError();
    var retry = byId('dashboard-retry');
    if (retry) retry.disabled = false;
    applySearchFilter();
  }

  function wireButtons() {
    var quickNewTask = byId('quick-new-task');
    if (quickNewTask) quickNewTask.addEventListener('click', function () { openDialog(); });
    var quickNewNote = byId('quick-new-note');
    if (quickNewNote) quickNewNote.addEventListener('click', function () {
      emit('note_write_ops.create_note', { title: 'Untitled note' });
    });
    var quickExport = byId('quick-export');
    if (quickExport) quickExport.addEventListener('click', function () {
      quickExport.disabled = true;
      emit('export_ops.export_all', {});
    });
    var retry = byId('dashboard-retry');
    if (retry) retry.addEventListener('click', function () {
      hideError();
      reload();
    });
    var dismiss = byId('dashboard-dismiss');
    if (dismiss) dismiss.addEventListener('click', function () { hideError(); });
    var cancel = byId('new-task-cancel');
    if (cancel) cancel.addEventListener('click', function () { closeDialog(); });
    var dialog = byId('new-task-dialog');
    if (dialog) dialog.addEventListener('cancel', function () { closeDialog(); });
    var form = byId('new-task-form');
    if (form) form.addEventListener('submit', function (event) {
      if (event && typeof event.preventDefault === 'function') event.preventDefault();
      var titleEl = byId('new-task-title');
      var descEl = byId('new-task-description');
      var statusEl = byId('new-task-status');
      var priorityEl = byId('new-task-priority');
      var title = titleEl ? String(titleEl.value || '').trim() : '';
      if (!title) {
        toast('Title is required', 'error');
        if (titleEl && typeof titleEl.focus === 'function') titleEl.focus();
        return;
      }
      var payload = { title: title };
      var description = descEl ? String(descEl.value || '').trim() : '';
      if (description) payload.description = description;
      var status = statusEl ? String(statusEl.value || '').trim() : '';
      var allowedStatus = ['backlog','queued','in_progress','blocked','done','cancelled'];
      if (status && allowedStatus.indexOf(status) !== -1) payload.status = status;
      var priority = priorityEl ? String(priorityEl.value || '').trim() : '';
      if (priority) payload.priority = priority;
      emit('task_create_ops.create_task', payload);
    });
  }

  function wireListens() {
    document.addEventListener('sh-refresh-data', function (event) {
      var payload = (event && event.detail) || {};
      applyState();
      reload();
    });
    document.addEventListener('sh-open-new-task', function (event) {
      var payload = (event && event.detail) || {};
      openDialog();
    });
    document.addEventListener('sh-theme-change', function (event) {
      var payload = (event && event.detail) || {};
      var d = dataOf(payload);
      var theme = d && d.theme ? String(d.theme) : '';
      if (theme) setState('theme', theme);
      applyState();
      var shell = document.querySelector('sh-app-shell');
      if (shell && theme) shell.setAttribute('theme', theme);
      var topbar = document.querySelector('sh-topbar');
      if (topbar && theme) topbar.setAttribute('theme', theme);
    });
    document.addEventListener('sh-global-search', function (event) {
      var payload = (event && event.detail) || {};
      var d = dataOf(payload);
      var query = d && d.query !== undefined ? String(d.query) : '';
      setState('global_search_query', query);
      applyState();
      var topbar = document.querySelector('sh-topbar');
      if (topbar) topbar.setAttribute('query', query);
      applySearchFilter(query);
    });
    document.addEventListener('dashboard_ops.get_dashboard.result', function (event) {
      var payload = (event && event.detail) || {};
      var d = payload || {};
      function isPlain(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
      var dashKeys = ['metrics','open_tasks','open','in_progress','blocked','completed_today','recent','recent_run_events','storage','tasks','task_queue','recent_activity','activity','items'];
      function hasDash(v) { if (!isPlain(v)) return false; for (var i = 0; i < dashKeys.length; i++) { if (dashKeys[i] in v) return true; } return false; }
      var candidates = [d.get_dashboard, d.data, d.result, d.detail, d];
      var unwrapped = null;
      for (var ci = 0; ci < candidates.length; ci++) { if (hasDash(candidates[ci])) { unwrapped = candidates[ci]; break; } }
      if (!unwrapped) unwrapped = isPlain(d.get_dashboard) ? d.get_dashboard : d;
      if (isPlain(unwrapped) && isPlain(unwrapped.get_dashboard)) unwrapped = unwrapped.get_dashboard;
      var hasError = (d && d.error) || (unwrapped && unwrapped.error);
      var statusCode = null;
      if (d && typeof d.status_code === 'number') statusCode = d.status_code;
      else if (unwrapped && typeof unwrapped.status_code === 'number') statusCode = unwrapped.status_code;
      if (hasError || (statusCode !== null && statusCode >= 400)) {
        setLoading(false);
        showError(errorMessage(payload, 'Failed to load dashboard.'));
        var emptyEl = byId('dashboard-empty');
        if (emptyEl) emptyEl.hidden = true;
        return;
      }
      render(payload);
    });
    document.addEventListener('dashboard_ops.get_dashboard.error', function (event) {
      var payload = (event && event.detail) || {};
      setLoading(false);
      showError(errorMessage(payload, 'Failed to load dashboard.'));
    });
    document.addEventListener('task_create_ops.create_task.result', function (event) {
      var payload = (event && event.detail) || {};
      var d = dataOf(payload);
      if ((d && d.error) || (d && typeof d.status_code === 'number' && d.status_code >= 400)) {
        toast(errorMessage(d, 'Failed to create task.'), 'error');
        return;
      }
      closeDialog();
      var form = byId('new-task-form');
      if (form && typeof form.reset === 'function') form.reset();
      toast('Task created', 'success');
      reload();
    });
    document.addEventListener('task_create_ops.create_task.error', function (event) {
      var payload = (event && event.detail) || {};
      toast(errorMessage(payload, 'Failed to create task.'), 'error');
    });
    document.addEventListener('note_write_ops.create_note.result', function (event) {
      var payload = (event && event.detail) || {};
      var d = dataOf(payload);
      if ((d && d.error) || (d && typeof d.status_code === 'number' && d.status_code >= 400)) {
        toast(errorMessage(d, 'Failed to create note.'), 'error');
        return;
      }
      toast('Note created', 'success');
      emit('sh-navigate', { page: 'notes' });
    });
    document.addEventListener('note_write_ops.create_note.error', function (event) {
      var payload = (event && event.detail) || {};
      toast(errorMessage(payload, 'Failed to create note.'), 'error');
    });
    document.addEventListener('export_ops.export_all.result', function (event) {
      var payload = (event && event.detail) || {};
      var btn = byId('quick-export');
      if (btn) btn.disabled = false;
      var d = dataOf(payload);
      if ((d && d.error) || (d && typeof d.status_code === 'number' && d.status_code >= 400)) {
        toast(errorMessage(d, 'Export failed.'), 'error');
        return;
      }
      try {
        var blob = new Blob([JSON.stringify(d, null, 2)], { type: 'application/json' });
        var url = URL.createObjectURL(blob);
        var a = document.createElement('a');
        a.href = url;
        a.download = 'export.json';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
      } catch (e) {}
      toast('Export downloaded', 'success');
    });
    document.addEventListener('export_ops.export_all.error', function (event) {
      var payload = (event && event.detail) || {};
      var btn = byId('quick-export');
      if (btn) btn.disabled = false;
      toast(errorMessage(payload, 'Export failed.'), 'error');
    });
  }

  applyState();
  if (!window.__dashboardListenersRegistered) {
    window.__dashboardListenersRegistered = true;
    wireButtons();
    wireListens();
    reload();
  }
