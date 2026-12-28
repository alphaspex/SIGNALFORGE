(function () {
  'use strict';

  async function parseJsonSafe(response) {
    try {
      var parsed = await response.json();
      return parsed && typeof parsed === 'object' ? parsed : {};
    } catch (e) {
      return {};
    }
  }

  function isErrorResponse(response, parsed) {
    if (!response.ok) return true;
    if (parsed && parsed.error) {
      if (typeof parsed.status_code === 'number') return parsed.status_code >= 400;
      return true;
    }
    return false;
  }

  function makeErrorPayload(response, parsed) {
    return {
      error: (parsed && parsed.error) || ('Request failed: ' + response.status),
      status_code: (parsed && parsed.status_code) || response.status
    };
  }

  function makeExceptionPayload(err) {
    return {
      error: err && err.message ? String(err.message) : String(err),
      status_code: 0
    };
  }

  function pickFields(payload, allowed) {
    var body = {};
    if (!payload || typeof payload !== 'object') return body;
    for (var i = 0; i < allowed.length; i++) {
      var key = allowed[i];
      if (Object.prototype.hasOwnProperty.call(payload, key) && payload[key] !== undefined) {
        body[key] = payload[key];
      }
    }
    return body;
  }

  if (!window.__dashboardBridgeRegistered) window.__dashboardBridgeRegistered = {};
  var __dashboardRegistered = window.__dashboardBridgeRegistered;

  if (!__dashboardRegistered['dashboard_ops.get_dashboard']) {
    __dashboardRegistered['dashboard_ops.get_dashboard'] = true;
    if (typeof tk !== 'undefined' && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('dashboard_ops.get_dashboard.result', '/api/dashboard', {}, 'dashboard_ops.get_dashboard', { method: 'GET', schema: {}, inputs: {} });
    }
    if (typeof tk !== 'undefined' && typeof tk.registerRoute === 'function') {
      tk.registerRoute('dashboard_ops.get_dashboard', 'dashboard_ops.get_dashboard.result');
    }
  }

  if (!__dashboardRegistered['task_create_ops.create_task']) {
    __dashboardRegistered['task_create_ops.create_task'] = true;
    if (typeof tk !== 'undefined' && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('task_create_ops.create_task.result', '/api/tasks', { title: 'string', description: 'string?', status: 'string?', priority: 'string?', tags: 'list?', due_at: 'string?' }, 'task_create_ops.create_task', { method: 'POST', schema: { title: 'string', description: 'string?', status: 'string?', priority: 'string?', tags: 'list?', due_at: 'string?' }, inputs: { title: 'string', description: 'string?', status: 'string?', priority: 'string?', tags: 'list?', due_at: 'string?' } });
    }
    if (typeof tk !== 'undefined' && typeof tk.registerRoute === 'function') {
      tk.registerRoute('task_create_ops.create_task', 'task_create_ops.create_task.result');
    }
  }

  if (!__dashboardRegistered['note_write_ops.create_note']) {
    __dashboardRegistered['note_write_ops.create_note'] = true;
    if (typeof tk !== 'undefined' && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('note_write_ops.create_note.result', '/api/notes', { title: 'string', body: 'string?', pinned: 'boolean?', tags: 'list?' }, 'note_write_ops.create_note', { method: 'POST', schema: { title: 'string', body: 'string?', pinned: 'boolean?', tags: 'list?' }, inputs: { title: 'string', body: 'string?', pinned: 'boolean?', tags: 'list?' } });
    }
    if (typeof tk !== 'undefined' && typeof tk.registerRoute === 'function') {
      tk.registerRoute('note_write_ops.create_note', 'note_write_ops.create_note.result');
    }
  }

  if (!__dashboardRegistered['export_ops.export_all']) {
    __dashboardRegistered['export_ops.export_all'] = true;
    if (typeof tk !== 'undefined' && typeof tk.registerEndpoint === 'function') {
      tk.registerEndpoint('export_ops.export_all.result', '/api/export', {}, 'export_ops.export_all', { method: 'GET', schema: {}, inputs: {} });
    }
    if (typeof tk !== 'undefined' && typeof tk.registerRoute === 'function') {
      tk.registerRoute('export_ops.export_all', 'export_ops.export_all.result');
    }
  }

  if (!window.__dashboardBridgeValidatorRegistered) {
    window.__dashboardBridgeValidatorRegistered = true;
    if (typeof tk !== 'undefined' && typeof tk.registerValidator === 'function') {
      tk.registerValidator(function (payload, signal) {
        if (payload === undefined || payload === null) return { ok: true };
        if (typeof payload !== 'object' || Array.isArray(payload)) {
          return { ok: false, error: 'Payload must be an object', status_code: 400 };
        }
        return { ok: true };
      });
    }
  }

  document.addEventListener('dashboard_ops.get_dashboard', async function (event) {
    var payload = (event && event.detail) || {};
    try {
      var response = await fetch('/api/dashboard', { method: 'GET', credentials: 'same-origin', headers: { 'Accept': 'application/json' } });
      var parsed = await parseJsonSafe(response);
      if (isErrorResponse(response, parsed)) {
        document.dispatchEvent(new CustomEvent('dashboard_ops.get_dashboard.error', { detail: makeErrorPayload(response, parsed), bubbles: true, composed: true }));
        return;
      }
      document.dispatchEvent(new CustomEvent('dashboard_ops.get_dashboard.result', { detail: parsed, bubbles: true, composed: true }));
    } catch (err) {
      document.dispatchEvent(new CustomEvent('dashboard_ops.get_dashboard.error', { detail: makeExceptionPayload(err), bubbles: true, composed: true }));
    }
  });

  document.addEventListener('task_create_ops.create_task', async function (event) {
    var payload = (event && event.detail) || {};
    try {
      var body = pickFields(payload || {}, ['title', 'description', 'status', 'priority', 'tags', 'due_at']);
      var response = await fetch('/api/tasks', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(body) });
      var parsed = await parseJsonSafe(response);
      if (isErrorResponse(response, parsed)) {
        document.dispatchEvent(new CustomEvent('task_create_ops.create_task.error', { detail: makeErrorPayload(response, parsed), bubbles: true, composed: true }));
        return;
      }
      document.dispatchEvent(new CustomEvent('task_create_ops.create_task.result', { detail: parsed, bubbles: true, composed: true }));
    } catch (err) {
      document.dispatchEvent(new CustomEvent('task_create_ops.create_task.error', { detail: makeExceptionPayload(err), bubbles: true, composed: true }));
    }
  });

  document.addEventListener('note_write_ops.create_note', async function (event) {
    var payload = (event && event.detail) || {};
    try {
      var body = pickFields(payload || {}, ['title', 'body', 'pinned', 'tags']);
      var response = await fetch('/api/notes', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' }, body: JSON.stringify(body) });
      var parsed = await parseJsonSafe(response);
      if (isErrorResponse(response, parsed)) {
        document.dispatchEvent(new CustomEvent('note_write_ops.create_note.error', { detail: makeErrorPayload(response, parsed), bubbles: true, composed: true }));
        return;
      }
      document.dispatchEvent(new CustomEvent('note_write_ops.create_note.result', { detail: parsed, bubbles: true, composed: true }));
    } catch (err) {
      document.dispatchEvent(new CustomEvent('note_write_ops.create_note.error', { detail: makeExceptionPayload(err), bubbles: true, composed: true }));
    }
  });

  document.addEventListener('export_ops.export_all', async function (event) {
    var payload = (event && event.detail) || {};
    try {
      var response = await fetch('/api/export', { method: 'GET', credentials: 'same-origin', headers: { 'Accept': 'application/json' } });
      var parsed = await parseJsonSafe(response);
      if (isErrorResponse(response, parsed)) {
        document.dispatchEvent(new CustomEvent('export_ops.export_all.error', { detail: makeErrorPayload(response, parsed), bubbles: true, composed: true }));
        return;
      }
      document.dispatchEvent(new CustomEvent('export_ops.export_all.result', { detail: parsed, bubbles: true, composed: true }));
    } catch (err) {
      document.dispatchEvent(new CustomEvent('export_ops.export_all.error', { detail: makeExceptionPayload(err), bubbles: true, composed: true }));
    }
  });
})();
