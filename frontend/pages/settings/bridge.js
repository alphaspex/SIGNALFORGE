(function () {
  'use strict';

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
  if (typeof tk !== 'undefined' && typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) {
      var p = payload || {};
      function isObject(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
      if (signal === 'import_ops.preview_import' || signal === 'import_ops.import_document') {
        if (!isObject(p) || !isObject(p.document)) return { ok: false, error: 'document must be an object', status_code: 400 };
      }
      if (signal === 'reset_ops.reset_all') {
        if (!isObject(p) || typeof p.confirmation !== 'string') return { ok: false, error: 'confirmation must be a string', status_code: 400 };
      }
      if (signal === 'settings_ops.update_settings') {
        if (Object.prototype.hasOwnProperty.call(p, 'theme') && typeof p.theme !== 'string') return { ok: false, error: 'theme must be a string', status_code: 400 };
        if (Object.prototype.hasOwnProperty.call(p, 'density') && typeof p.density !== 'string') return { ok: false, error: 'density must be a string', status_code: 400 };
      }
      if (signal === 'profile_ops.update_profile') {
        if (Object.prototype.hasOwnProperty.call(p, 'name') && typeof p.name !== 'string') return { ok: false, error: 'name must be a string', status_code: 400 };
        if (Object.prototype.hasOwnProperty.call(p, 'description') && typeof p.description !== 'string') return { ok: false, error: 'description must be a string', status_code: 400 };
      }
      return { ok: true };
    });
  }
  window.__settingsBridgeReady = true;
  window.dispatchEvent(new CustomEvent('tk-settings-bridge-ready'));
})();
