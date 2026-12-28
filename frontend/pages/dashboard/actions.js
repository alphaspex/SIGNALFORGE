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
    if (tk && typeof tk.listen === 'function') {
      tk.listen(name, handler);
    } else if (tk && typeof tk.on === 'function') {
      tk.on(name, handler);
    }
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
      var r = tk.emit(signal, payload || {});
      if (r && typeof r.catch === 'function') r.catch(function () {});
      return r;
    } catch (e) {
      return undefined;
    }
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
    var d = dataOf(payload);
    var dash = (d && d.get_dashboard) || d || {};
    if (dash && !dash.metrics && !dash.task_queue && !dash.tasks && !dash.recent_activity && !dash.activity && d && d.get_dashboard) dash = d.get_dashboard;
    var metrics = (dash && dash.metrics) || {};
    var keys = ['open', 'in_progress', 'blocked', 'completed_today', 'recent', 'storage'];
    var metricsEl = byId('dashboard-metrics');
    if (metricsEl) {
      var cards = metricsEl.querySelectorAll('sh-metric-card[data-metric]');
      cards.forEach(function (card) {
        var key = card.getAttribute('data-metric');
        if (key) card.setAttribute('value', metricValue(key, metrics[key] !== undefined ? metrics[key] : 0));
      });
    }
    var taskQueue = dash.task_queue || dash.tasks || dash.taskQueue || [];
    if (!Array.isArray(taskQueue)) taskQueue = [];
    var table = byId('dashboard-task-queue');
    var tbody = table ? table.querySelector('tbody') : null;
    if (tbody) {
      tbody.textContent = '';
      taskQueue.forEach(function (item) {
        var it = item || {};
        var tr = document.createElement('tr');
        var values = [
          String(it.title || it.name || ''),
          String(it.status || ''),
          String(it.priority || ''),
          String(it.updated_at || it.updated || it.created_at || '')
        ];
        values.forEach(function (v) {
          var td = document.createElement('td');
          td.textContent = v;
          tr.appendChild(td);
        });
        tbody.appendChild(tr);
      });
    }
    var activity = dash.recent_activity || dash.recentActivity || dash.activity || [];
    if (!Array.isArray(activity)) activity = [];
    var recentEl = byId('dashboard-recent-activity');
    if (recentEl) {
      recentEl.textContent = '';
      recentEl.hidden = false;
      if (activity.length) {
        var ul = document.createElement('ul');
        activity.forEach(function (item) {
          var it = item || {};
          var text = '';
          if (typeof it === 'string') {
            text = it;
          } else {
            text = String(it.content || it.title || it.message || it.type || it.description || '');
            if (!text) {
              try { text = JSON.stringify(it); } catch (e) { text = String(it); }
            }
            var when = it.created_at || it.updated_at || it.updated || '';
            if (when) text = text ? text + ' \u2014 ' + String(when) : String(when);
          }
          var li = document.createElement('li');
          li.textContent = text;
          ul.appendChild(li);
        });
        recentEl.appendChild(ul);
      }
    }
    var allZero = keys.every(function (k) { return isZeroMetric(metrics[k]); });
    var emptyEl = byId('dashboard-empty');
    if (emptyEl) {
      emptyEl.hidden = !(taskQueue.length === 0 && activity.length === 0 && allZero);
    }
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
      if (status) payload.status = status;
      var priority = priorityEl ? String(priorityEl.value || '').trim() : '';
      if (priority) payload.priority = priority;
      emit('task_create_ops.create_task', payload);
    });
  }

  function wireListens() {
    listen('sh-refresh-data', function () {
      applyState();
      reload();
    });
    listen('sh-open-new-task', function () { openDialog(); });
    listen('sh-theme-change', function (payload) {
      var d = dataOf(payload);
      var theme = d && d.theme ? String(d.theme) : '';
      if (theme) setState('theme', theme);
      applyState();
      var shell = document.querySelector('sh-app-shell');
      if (shell && theme) shell.setAttribute('theme', theme);
      var topbar = document.querySelector('sh-topbar');
      if (topbar && theme) topbar.setAttribute('theme', theme);
    });
    listen('sh-global-search', function (payload) {
      var d = dataOf(payload);
      var query = d && d.query !== undefined ? String(d.query) : '';
      setState('global_search_query', query);
      applyState();
      var topbar = document.querySelector('sh-topbar');
      if (topbar) topbar.setAttribute('query', query);
      applySearchFilter(query);
    });
    listen('dashboard_ops.get_dashboard.result', function (payload) { render(payload); });
    listen('dashboard_ops.get_dashboard.error', function (payload) {
      setLoading(false);
      showError(errorMessage(payload, 'Failed to load dashboard.'));
    });
    listen('task_create_ops.create_task.result', function (payload) {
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
    listen('task_create_ops.create_task.error', function (payload) {
      toast(errorMessage(payload, 'Failed to create task.'), 'error');
    });
    listen('note_write_ops.create_note.result', function (payload) {
      var d = dataOf(payload);
      if ((d && d.error) || (d && typeof d.status_code === 'number' && d.status_code >= 400)) {
        toast(errorMessage(d, 'Failed to create note.'), 'error');
        return;
      }
      toast('Note created', 'success');
      emit('sh-navigate', { page: 'notes' });
    });
    listen('note_write_ops.create_note.error', function (payload) {
      toast(errorMessage(payload, 'Failed to create note.'), 'error');
    });
    listen('export_ops.export_all.result', function (payload) {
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
    listen('export_ops.export_all.error', function (payload) {
      var btn = byId('quick-export');
      if (btn) btn.disabled = false;
      toast(errorMessage(payload, 'Export failed.'), 'error');
    });
  }

  applyState();
  wireButtons();
  wireListens();
  try {
    if (tk && typeof tk.onState === 'function') {
      ['theme', 'density', 'global_search_query', 'agent_profile', 'health_status'].forEach(function (key) {
        tk.onState(key, function () { applyState(); });
      });
    }
  } catch (e) {}
  reload();
})();
