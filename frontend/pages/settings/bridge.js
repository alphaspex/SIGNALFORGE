(function () {
  'use strict';

  function emitResult(signal, detail) {
    document.dispatchEvent(new CustomEvent(signal, { detail: detail, bubbles: true, composed: true }));
  }

  function isObject(v) {
    return v !== null && typeof v === 'object' && !Array.isArray(v);
  }

  function fail(resultSignal, message, isImport) {
    if (isImport) {
      emitResult(resultSignal, { valid: false, counts: {}, errors: [message], status_code: 400, error: message });
    } else {
      emitResult(resultSignal, { status_code: 400, error: message });
    }
  }

  function failHttp(resultSignal, message, code, isImport) {
    if (isImport) {
      emitResult(resultSignal, { valid: false, counts: {}, errors: [message], status_code: code, error: message });
    } else {
      emitResult(resultSignal, { status_code: code, error: message });
    }
  }

  async function callApi(path, method, body, resultSignal, isImport) {
    try {
      var options = { method: method };
      if (body !== undefined && body !== null) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(body);
      }
      var res = await fetch(path, options);
      var data = null;
      var parseFailed = false;
      try {
        data = await res.json();
      } catch (e) {
        parseFailed = true;
      }
      if (parseFailed) {
        var pmsg = 'Invalid JSON response';
        failHttp(resultSignal, pmsg, res.ok ? 0 : res.status, isImport);
        return;
      }
      if (!res.ok) {
        var msg = (data && typeof data.error === 'string' && data.error) || ('HTTP ' + res.status);
        failHttp(resultSignal, msg, res.status, isImport);
        return;
      }
      emitResult(resultSignal, data);
    } catch (err) {
      var message = String((err && err.message) || err || 'Network error');
      failHttp(resultSignal, message, 0, isImport);
    }
  }

  document.addEventListener('settings_ops.get_settings', function (event) {
    callApi('/api/settings', 'GET', null, 'settings_ops.get_settings:result', false);
  });

  document.addEventListener('settings_ops.update_settings', function (event) {
    var p = (event && event.detail) || {};
    if (!isObject(p)) p = {};
    var hasTheme = Object.prototype.hasOwnProperty.call(p, 'theme');
    var hasDensity = Object.prototype.hasOwnProperty.call(p, 'density');
    if (hasTheme && typeof p.theme !== 'string') { fail('settings_ops.update_settings:result', 'theme must be a string', false); return; }
    if (hasDensity && typeof p.density !== 'string') { fail('settings_ops.update_settings:result', 'density must be a string', false); return; }
    var body = {};
    if (hasTheme) body.theme = p.theme;
    if (hasDensity) body.density = p.density;
    callApi('/api/settings', 'PUT', body, 'settings_ops.update_settings:result', false);
  });

  document.addEventListener('profile_ops.get_profile', function (event) {
    callApi('/api/profile', 'GET', null, 'profile_ops.get_profile:result', false);
  });

  document.addEventListener('profile_ops.update_profile', function (event) {
    var p = (event && event.detail) || {};
    if (!isObject(p)) p = {};
    var hasName = Object.prototype.hasOwnProperty.call(p, 'name');
    var hasDescription = Object.prototype.hasOwnProperty.call(p, 'description');
    if (hasName && typeof p.name !== 'string') { fail('profile_ops.update_profile:result', 'name must be a string', false); return; }
    if (hasDescription && typeof p.description !== 'string') { fail('profile_ops.update_profile:result', 'description must be a string', false); return; }
    var body = {};
    if (hasName) body.name = p.name;
    if (hasDescription) body.description = p.description;
    callApi('/api/profile', 'PUT', body, 'profile_ops.update_profile:result', false);
  });

  document.addEventListener('export_ops.export_all', function (event) {
    callApi('/api/export', 'GET', null, 'export_ops.export_all:result', false);
  });

  document.addEventListener('import_ops.preview_import', function (event) {
    var p = (event && event.detail) || {};
    if (!isObject(p) || !isObject(p.document)) { fail('import_ops.preview_import:result', 'document must be an object', true); return; }
    callApi('/api/import/preview', 'POST', { document: p.document }, 'import_ops.preview_import:result', true);
  });

  document.addEventListener('import_ops.import_document', function (event) {
    var p = (event && event.detail) || {};
    if (!isObject(p) || !isObject(p.document)) { fail('import_ops.import_document:result', 'document must be an object', true); return; }
    callApi('/api/import', 'POST', { document: p.document }, 'import_ops.import_document:result', true);
  });

  document.addEventListener('reset_ops.reset_all', function (event) {
    var p = (event && event.detail) || {};
    if (!isObject(p) || typeof p.confirmation !== 'string') { fail('reset_ops.reset_all:result', 'confirmation must be a string', false); return; }
    callApi('/api/reset', 'POST', { confirmation: p.confirmation }, 'reset_ops.reset_all:result', false);
  });
  if (typeof tk !== 'undefined' && typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('settings_ops.get_settings', '/api/settings', {}, 'settings_ops.get_settings', { method: 'GET' });
    tk.registerEndpoint('settings_ops.update_settings', '/api/settings', { theme: 'string?', density: 'string?' }, 'settings_ops.update_settings', { method: 'PUT' });
    tk.registerEndpoint('profile_ops.get_profile', '/api/profile', {}, 'profile_ops.get_profile', { method: 'GET' });
    tk.registerEndpoint('profile_ops.update_profile', '/api/profile', { name: 'string?', description: 'string?' }, 'profile_ops.update_profile', { method: 'PUT' });
    tk.registerEndpoint('export_ops.export_all', '/api/export', {}, 'export_ops.export_all', { method: 'GET' });
    tk.registerEndpoint('import_ops.preview_import', '/api/import/preview', { document: 'dict' }, 'import_ops.preview_import', { method: 'POST' });
    tk.registerEndpoint('import_ops.import_document', '/api/import', { document: 'dict' }, 'import_ops.import_document', { method: 'POST' });
    tk.registerEndpoint('reset_ops.reset_all', '/api/reset', { confirmation: 'string' }, 'reset_ops.reset_all', { method: 'POST' });
  }
  if (typeof tk !== 'undefined' && typeof tk.registerRoute === 'function') {
    tk.registerRoute('settings_ops.get_settings', 'settings_ops.get_settings:result');
    tk.registerRoute('settings_ops.update_settings', 'settings_ops.update_settings:result');
    tk.registerRoute('profile_ops.get_profile', 'profile_ops.get_profile:result');
    tk.registerRoute('profile_ops.update_profile', 'profile_ops.update_profile:result');
    tk.registerRoute('export_ops.export_all', 'export_ops.export_all:result');
    tk.registerRoute('import_ops.preview_import', 'import_ops.preview_import:result');
    tk.registerRoute('import_ops.import_document', 'import_ops.import_document:result');
    tk.registerRoute('reset_ops.reset_all', 'reset_ops.reset_all:result');
  }
})();
