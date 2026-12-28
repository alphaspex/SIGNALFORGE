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
    } else if (signal === 'profile_ops.get_profile') {
      tk.setState('agent_profile', { error: message, retryable: true });
    } else if (signal === 'search_ops.search') {
      tk.setState('global_search_query', { error: message, retryable: true });
    } else if (signal === 'settings_ops.get_settings' || signal === 'settings_ops.update_settings') {
      tk.setState('theme', { error: message, retryable: true });
    }
    return { ok: false, error: message, status_code: statusCode, retryable: true };
  }

  function applyResult(signal, result) {
    if (!result || result.error) return handleError(signal, result);
    if (signal === 'profile_ops.get_profile') {
      tk.setState('agent_profile', result);
    } else if (signal === 'health_ops.get_health') {
      tk.setState('health_status', result.status);
    } else if (signal === 'search_ops.search') {
      tk.setState('global_search_query', result);
    } else if (signal === 'settings_ops.get_settings' || signal === 'settings_ops.update_settings') {
      if (typeof result.theme === 'string') tk.setState('theme', result.theme);
      if (typeof result.density === 'string') tk.setState('density', result.density);
    }
    return { ok: true };
  }

  function buildUpdateSettingsBody(detail) {
    var body = {};
    if (typeof detail.theme === 'string' && detail.theme.trim()) body.theme = detail.theme;
    if (typeof detail.density === 'string' && detail.density.trim()) body.density = detail.density;
    return body;
  }

  async function fetchJson(url, options) {
    var response = await fetch(url, options);
    var result = null;
    var parseFailed = false;
    try { result = await response.json(); } catch (e) { parseFailed = true; result = null; }
    if (parseFailed) {
      return { error: 'Failed to parse response', status_code: response.status || 500 };
    }
    if (!response.ok) {
      var message = (result && result.error) ? String(result.error) : 'Request failed with status ' + response.status;
      return { error: message, status_code: response.status || 500 };
    }
    if (result && result.error) {
      return { error: String(result.error), status_code: result.status_code || response.status || 500 };
    }
    return result;
  }

  async function handleRequest(signal, event) {
    var detail = (event && event.detail) || {};
    if (detail && detail.error && typeof detail.status_code !== 'undefined') {
      showToast(detail.error, 'error');
      return { ok: false, error: String(detail.error), status_code: detail.status_code || 500, retryable: true };
    }
    try {
      var result = null;
      if (signal === 'health_ops.get_health') {
        result = await fetchJson('/health', { method: 'GET' });
      } else if (signal === 'profile_ops.get_profile') {
        result = await fetchJson('/api/profile', { method: 'GET' });
      } else if (signal === 'search_ops.search') {
        result = await fetchJson('/api/search?q=' + encodeURIComponent(detail.q || ''), { method: 'GET' });
      } else if (signal === 'settings_ops.get_settings') {
        result = await fetchJson('/api/settings', { method: 'GET' });
      } else if (signal === 'settings_ops.update_settings') {
        var body = buildUpdateSettingsBody(detail);
        if (!body.theme && !body.density) {
          return handleError(signal, { error: 'require_at_least_one_of_theme_density', status_code: 500 });
        }
        result = await fetchJson('/api/settings', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      } else {
        return { ok: true };
      }
      return applyResult(signal, result);
    } catch (err) {
      return handleError(signal, { error: (err && err.message) ? String(err.message) : 'Request failed', status_code: (err && err.status_code) || 500 });
    }
  }

  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_health_ops.get_health']) {
    window['__sharedBridgeRegistered_health_ops.get_health'] = true;
    if (typeof tk.registerEndpoint === 'function') tk.registerEndpoint('health_ops.get_health', '/health', { schema: {}, inputs: {}, outputs: { status: 'string' } }, 'health_ops.get_health', { method: 'GET' });
    if (typeof tk.registerRoute === 'function') tk.registerRoute('health_ops.get_health', 'health_ops.get_health');
  }
  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_profile_ops.get_profile']) {
    window['__sharedBridgeRegistered_profile_ops.get_profile'] = true;
    if (typeof tk.registerEndpoint === 'function') tk.registerEndpoint('profile_ops.get_profile', '/api/profile', { schema: {}, inputs: {}, outputs: { id: 'int?', name: 'string?', description: 'string?', created_at: 'string?' } }, 'profile_ops.get_profile', { method: 'GET' });
    if (typeof tk.registerRoute === 'function') tk.registerRoute('profile_ops.get_profile', 'profile_ops.get_profile');
  }
  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_search_ops.search']) {
    window['__sharedBridgeRegistered_search_ops.search'] = true;
    if (typeof tk.registerEndpoint === 'function') tk.registerEndpoint('search_ops.search', '/api/search', { schema: { q: 'string' }, inputs: { q: 'string' }, outputs: { tasks: 'list?', notes: 'list?', artifacts: 'list?', status_code: 'int', error: 'string?' } }, 'search_ops.search', { method: 'GET' });
    if (typeof tk.registerRoute === 'function') tk.registerRoute('search_ops.search', 'search_ops.search');
  }
  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_settings_ops.get_settings']) {
    window['__sharedBridgeRegistered_settings_ops.get_settings'] = true;
    if (typeof tk.registerEndpoint === 'function') tk.registerEndpoint('settings_ops.get_settings', '/api/settings', { schema: {}, inputs: {}, outputs: { theme: 'string?', density: 'string?', status_code: 'int', error: 'string?' } }, 'settings_ops.get_settings', { method: 'GET' });
    if (typeof tk.registerRoute === 'function') tk.registerRoute('settings_ops.get_settings', 'settings_ops.get_settings');
  }
  if (typeof window !== 'undefined' && !window['__sharedBridgeRegistered_settings_ops.update_settings']) {
    window['__sharedBridgeRegistered_settings_ops.update_settings'] = true;
    if (typeof tk.registerEndpoint === 'function') tk.registerEndpoint('settings_ops.update_settings', '/api/settings', { schema: { theme: 'string?', density: 'string?' }, inputs: { theme: 'string?', density: 'string?' }, outputs: { theme: 'string?', density: 'string?', status_code: 'int', error: 'string?' } }, 'settings_ops.update_settings', { method: 'PUT' });
    if (typeof tk.registerRoute === 'function') tk.registerRoute('settings_ops.update_settings', 'settings_ops.update_settings');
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
    if (signal === 'settings_ops.update_settings') {
      var hasThemeRaw = typeof p.theme !== 'undefined';
      var hasDensityRaw = typeof p.density !== 'undefined';
      if (hasThemeRaw && typeof p.theme !== 'string') {
        showToast('Theme must be a string', 'error');
        return { ok: false, error: 'reject_non_string_values', retryable: true };
      }
      if (hasDensityRaw && typeof p.density !== 'string') {
        showToast('Density must be a string', 'error');
        return { ok: false, error: 'reject_non_string_values', retryable: true };
      }
      var hasTheme = hasThemeRaw && typeof p.theme === 'string' && p.theme.trim() !== '';
      var hasDensity = hasDensityRaw && typeof p.density === 'string' && p.density.trim() !== '';
      if (!hasTheme && !hasDensity) {
        showToast('At least one of theme or density is required', 'error');
        return { ok: false, error: 'require_at_least_one_of_theme_density', retryable: true };
      }
      if (hasTheme && ['light', 'dark', 'system'].indexOf(p.theme) === -1) {
        showToast('Theme must be light, dark, or system', 'error');
        return { ok: false, error: 'theme_in_light_dark_system', retryable: true };
      }
      if (hasDensity && ['comfortable', 'compact'].indexOf(p.density) === -1) {
        showToast('Density must be comfortable or compact', 'error');
        return { ok: false, error: 'density_in_comfortable_compact', retryable: true };
      }
      if (hasTheme) tk.setState('theme', p.theme);
      if (hasDensity) tk.setState('density', p.density);
      return { ok: true };
    }
    if (signal === 'profile_ops.get_profile' || signal === 'health_ops.get_health' || signal === 'settings_ops.get_settings') {
      return { ok: true };
    }
    return { ok: true };
  });

  if (typeof document !== 'undefined') {
    document.addEventListener('health_ops.get_health', function (event) { handleRequest('health_ops.get_health', event); });
    document.addEventListener('profile_ops.get_profile', function (event) { handleRequest('profile_ops.get_profile', event); });
    document.addEventListener('search_ops.search', function (event) { handleRequest('search_ops.search', event); });
    document.addEventListener('settings_ops.get_settings', function (event) { handleRequest('settings_ops.get_settings', event); });
    document.addEventListener('settings_ops.update_settings', function (event) { handleRequest('settings_ops.update_settings', event); });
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
