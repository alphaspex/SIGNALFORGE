// pages/settings/bridge.js
// Settings page bridge: synchronous top-level registration only.
// No DOMContentLoaded, timers, async deferral, or conditional guards.
// All endpoints, routes, and validator register exactly once in same tick.
// Contracts verbatim from routes.json / page_wiring settings.
// (1) settings_ops.get_settings GET /api/settings
// (2) profile_ops.get_profile GET /api/profile
// (3) settings_ops.update_settings PUT /api/settings
// (4) profile_ops.update_profile PUT /api/profile
// (5) export_ops.export_all GET /api/export
// (6) import_ops.import_document POST /api/import
// (7) import_ops.preview_import POST /api/import/preview
// (8) reset_ops.reset_all POST /api/reset
(function () {
  'use strict';
  tk.registerEndpoint('settings_ops.get_settings', '/api/settings', {}, 'settings_ops.get_settings', { method: 'GET' });
  tk.registerEndpoint('profile_ops.get_profile', '/api/profile', {}, 'profile_ops.get_profile', { method: 'GET' });
  tk.registerEndpoint('settings_ops.update_settings', '/api/settings', { theme: 'string?', density: 'string?' }, 'settings_ops.update_settings', { method: 'PUT' });
  tk.registerEndpoint('profile_ops.update_profile', '/api/profile', { name: 'string?', description: 'string?' }, 'profile_ops.update_profile', { method: 'PUT' });
  tk.registerEndpoint('export_ops.export_all', '/api/export', {}, 'export_ops.export_all', { method: 'GET' });
  tk.registerEndpoint('import_ops.import_document', '/api/import', { document: 'dict' }, 'import_ops.import_document', { method: 'POST' });
  tk.registerEndpoint('import_ops.preview_import', '/api/import/preview', { document: 'dict' }, 'import_ops.preview_import', { method: 'POST' });
  tk.registerEndpoint('reset_ops.reset_all', '/api/reset', { confirmation: 'string' }, 'reset_ops.reset_all', { method: 'POST' });
  tk.registerRoute('settings_ops.get_settings', 'settings_ops.get_settings:result');
  tk.registerRoute('profile_ops.get_profile', 'profile_ops.get_profile:result');
  tk.registerRoute('settings_ops.update_settings', 'settings_ops.update_settings:result');
  tk.registerRoute('profile_ops.update_profile', 'profile_ops.update_profile:result');
  tk.registerRoute('export_ops.export_all', 'export_ops.export_all:result');
  tk.registerRoute('import_ops.import_document', 'import_ops.import_document:result');
  tk.registerRoute('import_ops.preview_import', 'import_ops.preview_import:result');
  tk.registerRoute('reset_ops.reset_all', 'reset_ops.reset_all:result');
  tk.registerValidator(function (payload, signal) {
    var p = payload || {};
    function isObject(v) {
      return v !== null && typeof v === 'object' && !Array.isArray(v);
    }
    // import_document: document required object
    if (signal === 'import_ops.import_document') {
      if (!isObject(p.document)) {
        return { ok: false, error: 'document must be an object', status_code: 400 };
      }
    }
    // preview_import: document required object
    if (signal === 'import_ops.preview_import') {
      if (!isObject(p.document)) {
        return { ok: false, error: 'document must be an object', status_code: 400 };
      }
    }
    // reset_all: confirmation required string
    if (signal === 'reset_ops.reset_all') {
      if (typeof p.confirmation !== 'string') {
        return { ok: false, error: 'confirmation must be a string', status_code: 400 };
      }
    }
    // update_settings: theme optional string
    if (signal === 'settings_ops.update_settings') {
      if (Object.prototype.hasOwnProperty.call(p, 'theme') && typeof p.theme !== 'string') {
        return { ok: false, error: 'theme must be a string', status_code: 400 };
      }
      // update_settings: density optional string
      if (Object.prototype.hasOwnProperty.call(p, 'density') && typeof p.density !== 'string') {
        return { ok: false, error: 'density must be a string', status_code: 400 };
      }
    }
    // update_profile: name optional string
    if (signal === 'profile_ops.update_profile') {
      if (Object.prototype.hasOwnProperty.call(p, 'name') && typeof p.name !== 'string') {
        return { ok: false, error: 'name must be a string', status_code: 400 };
      }
      // update_profile: description optional string
      if (Object.prototype.hasOwnProperty.call(p, 'description') && typeof p.description !== 'string') {
        return { ok: false, error: 'description must be a string', status_code: 400 };
      }
    }
    // GET signals: no body required
    return { ok: true };
  });
  window.__settingsBridgeReady = true;
  window.dispatchEvent(new CustomEvent('tk-settings-bridge-ready'));
})();
