(function () {
  'use strict';

  var currentPage = 1;
  var pages = 1;
  var total = 0;
  var loading = false;

  function byId(id) {
    return document.getElementById(id);
  }

  function getValue(id) {
    var el = byId(id);
    if (!el) return '';
    var v = el.value;
    return v == null ? '' : String(v).trim();
  }

  function setHidden(el, hidden) {
    if (!el) return;
    if (hidden) el.setAttribute('hidden', '');
    else el.removeAttribute('hidden');
  }

  function setLoadingUI() {
    var prev = byId('runlog-prev');
    var next = byId('runlog-next');
    var info = byId('runlog-page-info');
    if (prev) prev.disabled = true;
    if (next) next.disabled = true;
    if (info) info.textContent = 'Loading...';
    setHidden(byId('runlog-empty'), true);
    setHidden(byId('runlog-error'), true);
    setHidden(byId('runlog-retry'), true);
  }

  function updatePaginationUI() {
    var prev = byId('runlog-prev');
    var next = byId('runlog-next');
    var info = byId('runlog-page-info');
    if (prev) prev.disabled = loading || currentPage <= 1;
    if (next) next.disabled = loading || currentPage >= pages;
    if (info && !loading) {
      info.textContent = 'Page ' + currentPage + ' of ' + pages + ' (' + total + ' events)';
    }
  }

  function buildPayload() {
    var payload = {};
    function isOmitted(v) {
      return v == null || v === '' || String(v).trim().toLowerCase() === 'all';
    }
    var taskRaw = getValue('runlog-task-filter');
    if (!isOmitted(taskRaw) && /^\d+$/.test(taskRaw)) {
      var taskId = parseInt(taskRaw, 10);
      if (taskId > 0) payload.task_id = taskId;
    }
    var type = getValue('runlog-type-filter');
    if (!isOmitted(type)) payload.type = type;
    var severity = getValue('runlog-severity-filter');
    if (!isOmitted(severity)) payload.severity = severity;
    var dateFrom = getValue('runlog-date-from');
    if (!isOmitted(dateFrom)) payload.date_from = dateFrom;
    var dateTo = getValue('runlog-date-to');
    if (!isOmitted(dateTo)) payload.date_to = dateTo;
    payload.page = parseInt(currentPage, 10) || 1;
    return payload;
  }

  function reload() {
    loading = true;
    setLoadingUI();
    try {
      var q = null;
      try { q = tk.getState('global_search_query'); } catch (e) { q = null; }
      void q;
      var payload = buildPayload();
      document.dispatchEvent(new CustomEvent('run_event_list_ops.list_run_events', { detail: payload, bubbles: true, composed: true }));
    } catch (e) {
      loading = false;
      showError((e && e.message) ? e.message : 'Failed to load run events');
    }
  }

  function showError(message) {
    var errorEl = byId('runlog-error');
    var list = byId('runlog-list');
    var msg = message || 'Failed to load run events';
    if (list) {
      while (list.firstChild) list.removeChild(list.firstChild);
    }
    setHidden(byId('runlog-empty'), true);
    if (errorEl) {
      var span = errorEl.querySelector('.runlog-error-message');
      if (span) span.textContent = msg;
      setHidden(errorEl, false);
    }
    var retry = byId('runlog-retry');
    if (retry) retry.disabled = false;
    var info = byId('runlog-page-info');
    if (info) info.textContent = 'Page ' + currentPage + ' of ' + pages + ' (' + total + ' events)';
    updatePaginationUI();
    document.dispatchEvent(new CustomEvent('sh-toast', { detail: { message: msg, type: 'error' }, bubbles: true, composed: true }));
  }

  function eventText(item) {
    if (!item) return '';
    if (item.content != null) return String(item.content);
    if (item.message != null) return String(item.message);
    if (item.text != null) return String(item.text);
    if (item.event != null) return String(item.event);
    return '';
  }

  function renderItems(items) {
    var list = byId('runlog-list');
    if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    items.forEach(function (item) {
      var safeItem = item || {};
      var li = document.createElement('li');
      li.className = 'runlog-card';

      var contentEl = document.createElement('div');
      contentEl.className = 'runlog-content';
      contentEl.textContent = eventText(safeItem);
      li.appendChild(contentEl);

      var meta = document.createElement('div');
      meta.className = 'runlog-meta';

      var typeEl = document.createElement('span');
      typeEl.className = 'runlog-type';
      typeEl.textContent = safeItem.type != null ? String(safeItem.type) : '';
      meta.appendChild(typeEl);

      var sevEl = document.createElement('span');
      sevEl.className = 'runlog-severity';
      sevEl.textContent = safeItem.severity != null ? String(safeItem.severity) : '';
      meta.appendChild(sevEl);

      var timeEl = document.createElement('span');
      timeEl.className = 'runlog-timestamp';
      timeEl.textContent = safeItem.created_at != null ? String(safeItem.created_at) : '';
      meta.appendChild(timeEl);

      li.appendChild(meta);

      if (safeItem.task_id != null && safeItem.task_id !== '') {
        var taskId = safeItem.task_id;
        var taskBtn = document.createElement('button');
        taskBtn.type = 'button';
        taskBtn.className = 'runlog-btn runlog-task-link';
        taskBtn.textContent = 'Task #' + String(taskId);
        taskBtn.addEventListener('click', function () {
          try { tk.setState('selected_task_id', taskId); } catch (e) {}
          document.dispatchEvent(new CustomEvent('sh-navigate', { detail: { page: 'tasks' }, bubbles: true, composed: true }));
        });
        li.appendChild(taskBtn);
      }

      var copyBtn = document.createElement('button');
      copyBtn.type = 'button';
      copyBtn.className = 'runlog-btn runlog-copy';
      copyBtn.id = 'copy-event-' + (safeItem.id != null ? String(safeItem.id) : '');
      copyBtn.textContent = 'Copy';
      copyBtn.addEventListener('click', async function () {
        var text = eventText(safeItem);
        var copied = false;
        try {
          if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
            await navigator.clipboard.writeText(text);
            copied = true;
          }
        } catch (e) {
          copied = false;
        }
        if (!copied) {
          var ta = null;
          try {
            ta = document.createElement('textarea');
            ta.value = text;
            ta.setAttribute('readonly', '');
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            ta.setSelectionRange(0, ta.value.length);
            copied = document.execCommand('copy');
            document.body.removeChild(ta);
          } catch (e2) {
            copied = false;
            try { if (ta && ta.parentNode) ta.parentNode.removeChild(ta); } catch (e3) {}
          }
        }
        if (copied) {
          document.dispatchEvent(new CustomEvent('sh-toast', { detail: { message: 'Copied', type: 'success' }, bubbles: true, composed: true }));
        } else {
          document.dispatchEvent(new CustomEvent('sh-toast', { detail: { message: 'Copy failed', type: 'error' }, bubbles: true, composed: true }));
        }
      });
      li.appendChild(copyBtn);

      list.appendChild(li);
    });
  }

  function handleListResult(payload) {
    var data = payload || {};
    if (data && data.items === undefined) {
      if (data.data && typeof data.data === 'object') data = data.data;
      else if (data.result && typeof data.result === 'object') data = data.result;
    }
    loading = false;
    var statusCode = parseInt(data.status_code, 10);
    if (isNaN(statusCode)) statusCode = null;
    var errorMsg = data.error ? String(data.error) : '';
    if (errorMsg || (statusCode !== null && statusCode >= 400)) {
      showError(errorMsg || 'Failed to load run events');
      return;
    }
    var items = [];
    if (Array.isArray(data)) items = data;
    else if (Array.isArray(data.items)) items = data.items;
    else if (Array.isArray(data.run_events)) items = data.run_events;
    else if (Array.isArray(data.records)) items = data.records;
    currentPage = parseInt(data.page, 10) || 1;
    pages = parseInt(data.pages, 10) || 1;
    total = parseInt(data.total, 10);
    if (isNaN(total)) total = items.length;
    if (pages < 1) pages = 1;
    if (currentPage < 1) currentPage = 1;
    setHidden(byId('runlog-error'), true);
    setHidden(byId('runlog-retry'), true);
    if (items.length === 0) {
      var list = byId('runlog-list');
      if (list) {
        while (list.firstChild) list.removeChild(list.firstChild);
      }
      setHidden(byId('runlog-empty'), false);
    } else {
      setHidden(byId('runlog-empty'), true);
      renderItems(items);
    }
    var info = byId('runlog-page-info');
    if (info) info.textContent = 'Page ' + currentPage + ' of ' + pages + ' (' + total + ' events)';
    updatePaginationUI();
  }

  function bindFilters() {
    var ids = ['runlog-task-filter', 'runlog-type-filter', 'runlog-severity-filter', 'runlog-date-from', 'runlog-date-to'];
    ids.forEach(function (id) {
      var el = byId(id);
      if (!el) return;
      var handler = function () {
        currentPage = 1;
        reload();
      };
      el.addEventListener('change', handler);
      el.addEventListener('input', handler);
    });
  }

  function bindControls() {
    var prev = byId('runlog-prev');
    if (prev) {
      prev.addEventListener('click', function () {
        if (currentPage > 1) {
          currentPage--;
          reload();
        }
      });
    }
    var next = byId('runlog-next');
    if (next) {
      next.addEventListener('click', function () {
        if (currentPage < pages) {
          currentPage++;
          reload();
        }
      });
    }
    var retry = byId('runlog-retry');
    if (retry) {
      retry.addEventListener('click', function () {
        setHidden(byId('runlog-error'), true);
        reload();
      });
    }
    var dismiss = byId('runlog-dismiss');
    if (dismiss) {
      dismiss.addEventListener('click', function () {
        setHidden(byId('runlog-error'), true);
      });
    }
  }

  function bindListens() {
    if (window.__runlogListenersRegistered) return;
    window.__runlogListenersRegistered = true;
    document.addEventListener('runlog:list-result', function (event) {
      var d = (event && event.detail) || {};
      var payload = d;
      if (payload && payload.items === undefined) {
        if (payload.data && typeof payload.data === 'object') payload = payload.data;
        else if (payload.result && typeof payload.result === 'object') payload = payload.result;
      }
      if (payload && payload.items === undefined) {
        if (payload.data && typeof payload.data === 'object') payload = payload.data;
        else if (payload.result && typeof payload.result === 'object') payload = payload.result;
      }
      handleListResult(payload);
    });
    document.addEventListener('sh-refresh-data', function (event) {
      var payload = (event && event.detail) || {};
      void payload;
      reload();
    });
    document.addEventListener('global_search_query', function (event) {
      var d = (event && event.detail) || {};
      var query = '';
      if (typeof d === 'string') query = d.trim();
      else if (d && typeof d === 'object') query = String(d.query || d.q || d.value || '').trim();
      if (!query) {
        try {
          var stateQuery = tk.getState('global_search_query');
          if (stateQuery != null) query = String(stateQuery).trim();
        } catch (e) {}
      }
      if (/^\d+$/.test(query)) {
        var taskFilter = byId('runlog-task-filter');
        if (taskFilter) taskFilter.value = query;
      }
      currentPage = 1;
      reload();
    });
    document.addEventListener('sh-global-search', function (event) {
      var d = (event && event.detail) || {};
      var query = '';
      try { query = String((d && (d.query || d.q || d.value)) || '').trim(); } catch (e) { query = ''; }
      if (!query) {
        try {
          var stateQuery = tk.getState('global_search_query');
          if (stateQuery != null) query = String(stateQuery).trim();
        } catch (e) {}
      }
      if (/^\d+$/.test(query)) {
        var taskFilter = byId('runlog-task-filter');
        if (taskFilter) taskFilter.value = query;
      }
      currentPage = 1;
      reload();
    });
  }

  bindFilters();
  bindControls();
  bindListens();
  updatePaginationUI();
  reload();
})();
