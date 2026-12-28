(function () {
  if (typeof tk === 'undefined') return;
  if (window.__runlogBridgeRegistered) return;
  window.__runlogBridgeRegistered = true;

  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint(
      'run_event_list_ops.list_run_events',
      '/api/run-events',
      {
        inputs: {
          task_id: 'int?',
          type: 'string?',
          severity: 'string?',
          date_from: 'string?',
          date_to: 'string?',
          page: 'int?'
        },
        outputs: {
          items: 'list',
          page: 'int',
          page_size: 'int',
          pages: 'int',
          total: 'int',
          status_code: 'int',
          error: 'string?'
        }
      },
      'run_event_list_ops.list_run_events',
      { method: 'GET' }
    );
  }

  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('run_event_list_ops.list_run_events', 'runlog:list-result');
  }

  tk.registerValidator(function (payload, signal) {
    if (signal !== 'run_event_list_ops.list_run_events') return { ok: true };
    var p = payload || {};
    if (p.page !== undefined && p.page !== null && p.page !== '') {
      var pageNum = Number(p.page);
      if (!Number.isInteger(pageNum) || pageNum < 1) return { ok: false, error: 'page must be a positive integer' };
    }
    if (p.task_id !== undefined && p.task_id !== null && p.task_id !== '') {
      var taskNum = Number(p.task_id);
      if (!Number.isInteger(taskNum)) return { ok: false, error: 'task_id must be an integer' };
    }
    var stringKeys = ['type', 'severity', 'date_from', 'date_to'];
    for (var i = 0; i < stringKeys.length; i++) {
      var key = stringKeys[i];
      if (p[key] !== undefined && p[key] !== null && typeof p[key] !== 'string') {
        return { ok: false, error: key + ' must be a string' };
      }
    }
    return { ok: true };
  });

  document.addEventListener('run_event_list_ops.list_run_events', async function (event) {
    var p = (event && event.detail) || {};
    var statusCode = 500;
    try {
      var params = new URLSearchParams();
      var keys = ['task_id', 'type', 'severity', 'date_from', 'date_to', 'page'];
      for (var i = 0; i < keys.length; i++) {
        var key = keys[i];
        var value = p[key];
        if (value === undefined || value === null || value === '') continue;
        if (typeof value === 'string') {
          var trimmed = value.trim();
          if (trimmed === '' || trimmed === 'all') continue;
        }
        params.set(key, String(value));
      }
      var qs = params.toString();
      var url = '/api/run-events' + (qs ? '?' + qs : '');
      var response = await fetch(url, {
        method: 'GET',
        credentials: 'same-origin',
        headers: { Accept: 'application/json' }
      });
      statusCode = response.status || 500;
      var data = await response.json();
      if (!response.ok || (data && typeof data.status_code === 'number' && data.status_code >= 400)) {
        var httpError = (data && data.error) ? String(data.error) : ('HTTP ' + statusCode);
        document.dispatchEvent(new CustomEvent('runlog:list-result', { detail: {
          items: [],
          page: p.page || 1,
          page_size: 0,
          pages: 1,
          total: 0,
          status_code: statusCode,
          error: httpError
        }, bubbles: true, composed: true }));
        return;
      }
      var items = Array.isArray(data.items) ? data.items : [];
      document.dispatchEvent(new CustomEvent('runlog:list-result', { detail: {
        items: items,
        page: data.page !== undefined ? data.page : (p.page || 1),
        page_size: data.page_size !== undefined ? data.page_size : 0,
        pages: data.pages !== undefined ? data.pages : 1,
        total: data.total !== undefined ? data.total : 0,
        status_code: data.status_code !== undefined ? data.status_code : statusCode,
        error: data.error !== undefined ? data.error : undefined
      }, bubbles: true, composed: true }));
    } catch (err) {
      var message = err && err.message ? String(err.message) : String(err || 'Request failed');
      document.dispatchEvent(new CustomEvent('runlog:list-result', { detail: {
        items: [],
        page: p.page || 1,
        page_size: 0,
        pages: 1,
        total: 0,
        status_code: statusCode || 500,
        error: message
      }, bubbles: true, composed: true }));
    }
  });
})();
