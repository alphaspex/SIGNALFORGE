(function () {
  'use strict';
  if (typeof tk === 'undefined' || !tk) return;

  tk.registerEndpoint('profile_ops.get_profile', '/api/profile', {}, 'profile_ops.get_profile', { method: 'GET' });
  tk.registerEndpoint('profile_ops.update_profile', '/api/profile', { name: 'string?', description: 'string?' }, 'profile_ops.update_profile', { method: 'PUT' });
  tk.registerEndpoint('settings_ops.get_settings', '/api/settings', {}, 'settings_ops.get_settings', { method: 'GET' });
  tk.registerEndpoint('settings_ops.update_settings', '/api/settings', { theme: 'string?', density: 'string?' }, 'settings_ops.update_settings', { method: 'PUT' });
  tk.registerEndpoint('export_ops.export_all', '/api/export', {}, 'export_ops.export_all', { method: 'GET' });
  tk.registerEndpoint('import_ops.preview_import', '/api/import/preview', { document: 'dict' }, 'import_ops.preview_import', { method: 'POST' });
  tk.registerEndpoint('import_ops.import_document', '/api/import', { document: 'dict' }, 'import_ops.import_document', { method: 'POST' });
  tk.registerEndpoint('reset_ops.reset_all', '/api/reset', { confirmation: 'string' }, 'reset_ops.reset_all', { method: 'POST' });

  tk.registerRoute('profile_ops.get_profile', 'profile_ops.get_profile:result');
  tk.registerRoute('profile_ops.update_profile', 'profile_ops.update_profile:result');
  tk.registerRoute('settings_ops.get_settings', 'settings_ops.get_settings:result');
  tk.registerRoute('settings_ops.update_settings', 'settings_ops.update_settings:result');
  tk.registerRoute('export_ops.export_all', 'export_ops.export_all:result');
  tk.registerRoute('import_ops.preview_import', 'import_ops.preview_import:result');
  tk.registerRoute('import_ops.import_document', 'import_ops.import_document:result');
  tk.registerRoute('reset_ops.reset_all', 'reset_ops.reset_all:result');

  tk.registerValidator(function (payload, signal) {
    var p = payload || {};
    function isStr(v) { return typeof v === 'string'; }
    function isObj(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
    if (signal === 'profile_ops.update_profile') {
      if (p.name !== undefined && p.name !== null && !isStr(p.name)) return { ok: false, error: 'name must be a string' };
      if (p.description !== undefined && p.description !== null && !isStr(p.description)) return { ok: false, error: 'description must be a string' };
    }
    if (signal === 'settings_ops.update_settings') {
      if (p.theme !== undefined && p.theme !== null && !isStr(p.theme)) return { ok: false, error: 'theme must be a string' };
      if (p.density !== undefined && p.density !== null && !isStr(p.density)) return { ok: false, error: 'density must be a string' };
    }
    if (signal === 'import_ops.preview_import' || signal === 'import_ops.import_document') {
      if (!isObj(p.document)) return { ok: false, error: 'document must be an object' };
    }
    if (signal === 'reset_ops.reset_all') {
      if (!isStr(p.confirmation)) return { ok: false, error: 'confirmation must be a string' };
    }
    return { ok: true };
  });

  async function callApi(path, method, body, resultSignal, isImport) {
    try {
      var options = { method: method };
      if (body !== undefined && body !== null) {
        options.headers = { 'Content-Type': 'application/json' };
        options.body = JSON.stringify(body);
      }
      var res = await fetch(path, options);
      var data = {};
      try { data = await res.json(); } catch (e) { data = {}; }
      if (!data || typeof data !== 'object') data = {};
      if (!res.ok && data.error === undefined && data.status_code === undefined) {
        var msg = 'HTTP ' + res.status;
        if (isImport) {
          tk.emit(resultSignal, { valid: false, counts: {}, errors: [msg], status_code: res.status, error: msg });
        } else {
          tk.emit(resultSignal, { status_code: res.status, error: msg });
        }
        return;
      }
      tk.emit(resultSignal, data);
    } catch (err) {
      var message = String((err && err.message) || err || 'Network error');
      if (isImport) {
        tk.emit(resultSignal, { valid: false, counts: {}, errors: [message], status_code: 0, error: message });
      } else {
        tk.emit(resultSignal, { status_code: 0, error: message });
      }
    }
  }

  tk.listen('profile_ops.get_profile', function (payload) {
    return callApi('/api/profile', 'GET', null, 'profile_ops.get_profile:result', false);
  });

  tk.listen('profile_ops.update_profile', function (payload) {
    var p = payload || {};
    return callApi('/api/profile', 'PUT', { name: p.name, description: p.description }, 'profile_ops.update_profile:result', false);
  });

  tk.listen('settings_ops.get_settings', function (payload) {
    return callApi('/api/settings', 'GET', null, 'settings_ops.get_settings:result', false);
  });

  tk.listen('settings_ops.update_settings', function (payload) {
    var p = payload || {};
    return callApi('/api/settings', 'PUT', { theme: p.theme, density: p.density }, 'settings_ops.update_settings:result', false);
  });

  tk.listen('export_ops.export_all', function (payload) {
    return callApi('/api/export', 'GET', null, 'export_ops.export_all:result', false);
  });

  tk.listen('import_ops.preview_import', function (payload) {
    var p = payload || {};
    return callApi('/api/import/preview', 'POST', { document: p.document }, 'import_ops.preview_import:result', true);
  });

  tk.listen('import_ops.import_document', function (payload) {
    var p = payload || {};
    return callApi('/api/import', 'POST', { document: p.document }, 'import_ops.import_document:result', true);
  });

  tk.listen('reset_ops.reset_all', function (payload) {
    var p = payload || {};
    return callApi('/api/reset', 'POST', { confirmation: p.confirmation }, 'reset_ops.reset_all:result', false);
  });
})();
