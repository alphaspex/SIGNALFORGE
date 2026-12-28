(function () {
  'use strict';
  if (typeof tk === 'undefined') return;

  function showToast(message, type) {
    if (typeof document === 'undefined' || typeof CustomEvent === 'undefined') return;
    document.dispatchEvent(new CustomEvent('sh-toast', {
      detail: { message: String(message || 'Request failed'), type: String(type || 'error') },
      bubbles: true,
      composed: true
    }));
  }

  function emitSignalError(signal, message, statusCode) {
    if (typeof document === 'undefined' || typeof CustomEvent === 'undefined') return;
    document.dispatchEvent(new CustomEvent(signal, {
      detail: { error: String(message || 'Request failed'), status_code: statusCode || 500 },
      bubbles: true,
      composed: true
    }));
  }

  function handleError(signal, result) {
    var message = (result && result.error) ? String(result.error) : 'Request failed';
    var statusCode = (result && (result.status_code || result.status)) || 500;
    showToast(message, 'error');
    emitSignalError(signal, message, statusCode);
    if (signal === 'health_ops.get_health') {
      tk.setState('health_status', { status: 'error', error: message, retryable: true });
    } else if (signal === 'search_ops.search') {
      tk.setState('global_search_query', { error: message, retryable: true });
    }
    return { ok: false, error: message, status_code: statusCode, retryable: true };
  }

  function applyResult(signal, result) {
    if (!result || result.error) return handleError(signal, result);
    if (signal === 'health_ops.get_health') {
      tk.setState('health_status', result.status);
    } else if (signal === 'search_ops.search') {
      tk.setState('global_search_query', result);
    }
    return { ok: true };
  }

  function handleRequest(signal, event) {
    var detail = (event && event.detail) || {};
    if (detail && detail.error) {
      showToast(detail.error, 'error');
      if (signal === 'health_ops.get_health') {
        tk.setState('health_status', { status: 'error', error: String(detail.error), retryable: true });
      } else if (signal === 'search_ops.search') {
        tk.setState('global_search_query', { error: String(detail.error), retryable: true });
      }
      return { ok: false, error: String(detail.error), status_code: detail.status_code || 500, retryable: true };
    }
    var hasResult = false;
    if (signal === 'health_ops.get_health' && typeof detail.status === 'string') hasResult = true;
    if (signal === 'search_ops.search' && (typeof detail.tasks !== 'undefined' || typeof detail.notes !== 'undefined' || typeof detail.artifacts !== 'undefined')) hasResult = true;
    if (hasResult) return applyResult(signal, detail);
    return { ok: true };
  }

  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_health_ops.get_health']) {
    window['__sharedBridgeRegistered_health_ops.get_health'] = true;
    tk.registerEndpoint('health_ops.get_health', '/health', {}, 'health_ops.get_health', { method: 'GET' });
    tk.registerRoute('health_ops.get_health', 'health_ops.get_health');
  }
  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_search_ops.search']) {
    window['__sharedBridgeRegistered_search_ops.search'] = true;
    tk.registerEndpoint('search_ops.search', '/api/search', { q: 'string' }, 'search_ops.search', { method: 'GET' });
    tk.registerRoute('search_ops.search', 'search_ops.search');
  }

  if (typeof tk.registerValidator === 'function') tk.registerValidator(function (payload, signal) {
    var p = payload || {};
    if (signal === 'search_ops.search') {
      if (typeof p.q !== 'string' || !p.q.trim()) {
        showToast('Search query is required', 'error');
        return { ok: false, error: 'q is required and must be a non-empty string', retryable: true };
      }
      tk.setState('global_search_query', p.q);
      return { ok: true };
    }
    if (signal === 'health_ops.get_health') {
      return { ok: true };
    }
    return { ok: true };
  });

  if (typeof document !== 'undefined') {
    document.addEventListener('health_ops.get_health', function (event) { handleRequest('health_ops.get_health', event); });
    document.addEventListener('search_ops.search', function (event) { handleRequest('search_ops.search', event); });
    document.addEventListener('sh-theme-change', function (event) {
      var detail = (event && event.detail) || {};
      if (typeof detail.theme === 'string') tk.setState('theme', detail.theme);
      if (typeof detail.density === 'string') tk.setState('density', detail.density);
    });
    document.addEventListener('sh-global-search', function (event) {
      var detail = (event && event.detail) || {};
      if (typeof detail.q === 'string') tk.setState('global_search_query', detail.q);
    });
  }

  tk.applyResult = applyResult;
  tk.handleError = handleError;
  tk.handleRequest = handleRequest;
})();
