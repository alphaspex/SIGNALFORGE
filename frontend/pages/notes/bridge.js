// pages/notes/bridge.js - notes page bridge (bus endpoints -> backend routes -> result signals)
(function () {
  'use strict';
  var tk = (typeof window !== 'undefined' ? window.tk : undefined) || (typeof tk !== 'undefined' ? tk : undefined);
  if (!tk) return;

  function unwrap(payload) {
    if (payload && typeof payload === 'object' && !Array.isArray(payload)) {
      var keys = Object.keys(payload);
      if (keys.length === 1 && keys[0] === 'detail' && payload.detail && typeof payload.detail === 'object') return payload.detail;
    }
    return payload || {};
  }
  function isPositiveInt(v) { return Number.isInteger(v) && v > 0; }

  function validateList(payload) {
    if (payload.pinned !== undefined && payload.pinned !== null && payload.pinned !== '' && payload.pinned !== 'all') {
      if (typeof payload.pinned === 'boolean') {
        // boolean true/false accepted; bus sends String(boolean) as 'true'/'false'
      } else {
        var p = String(payload.pinned).toLowerCase();
        if (p !== 'true' && p !== 'false' && p !== 'all') return { ok: false, error: 'pinned must be true or false' };
      }
    }
    if (payload.page !== undefined && payload.page !== null && payload.page !== '') {
      var n = parseInt(payload.page, 10);
      if (isNaN(n) || n < 1) return { ok: false, error: 'page must be an integer >= 1' };
    }
    return { ok: true };
  }
  function validateId(payload) {
    if (!isPositiveInt(payload.id)) return { ok: false, error: 'id must be a positive integer' };
    return { ok: true };
  }
  function validateCreate(payload) {
    if (typeof payload.title !== 'string' || !payload.title.trim()) return { ok: false, error: 'title is required' };
    if (payload.title.trim().length > 500) return { ok: false, error: 'title must be at most 500 characters' };
    if (payload.body !== undefined && payload.body !== null && (typeof payload.body !== 'string' || payload.body.length > 100000)) return { ok: false, error: 'body must be a string of at most 100000 characters' };
    if (payload.tags !== undefined && payload.tags !== null && (!Array.isArray(payload.tags) || payload.tags.length > 20)) return { ok: false, error: 'tags must be a list of at most 20 items' };
    if (payload.pinned !== undefined && payload.pinned !== null && typeof payload.pinned !== 'boolean') return { ok: false, error: 'pinned must be a boolean' };
    return { ok: true };
  }
  function validateUpdate(payload) {
    var idCheck = validateId(payload);
    if (!idCheck.ok) return idCheck;
    if (payload.title !== undefined && payload.title !== null && (typeof payload.title !== 'string' || !payload.title.trim() || payload.title.trim().length > 500)) return { ok: false, error: 'title must be a non-empty string of at most 500 characters' };
    if (payload.body !== undefined && payload.body !== null && (typeof payload.body !== 'string' || payload.body.length > 100000)) return { ok: false, error: 'body must be a string of at most 100000 characters' };
    if (payload.tags !== undefined && payload.tags !== null && (!Array.isArray(payload.tags) || payload.tags.length > 20)) return { ok: false, error: 'tags must be a list of at most 20 items' };
    if (payload.pinned !== undefined && payload.pinned !== null && typeof payload.pinned !== 'boolean') return { ok: false, error: 'pinned must be a boolean' };
    return { ok: true };
  }

  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('note_list_ops.list_notes', '/api/notes', { page: 'any?', pinned: 'any?', q: 'string?', tag: 'string?' }, 'note_list_ops.list_notes', { method: 'GET' });
    tk.registerEndpoint('note_detail_ops.get_note', '/api/notes/{id}', { id: 'int' }, 'note_detail_ops.get_note', { method: 'GET' });
    tk.registerEndpoint('note_write_ops.create_note', '/api/notes', { body: 'string?', pinned: 'boolean?', tags: 'list?', title: 'string' }, 'note_write_ops.create_note', { method: 'POST' });
    tk.registerEndpoint('note_write_ops.update_note', '/api/notes/{id}', { body: 'string?', id: 'int', pinned: 'boolean?', tags: 'list?', title: 'string?' }, 'note_write_ops.update_note', { method: 'PUT' });
    tk.registerEndpoint('note_detail_ops.delete_note', '/api/notes/{id}', { id: 'int' }, 'note_detail_ops.delete_note', { method: 'DELETE' });
  }

  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('note_list_ops.list_notes', 'notes:list-result');
    tk.registerRoute('note_detail_ops.get_note', 'notes:detail-result');
    tk.registerRoute('note_write_ops.create_note', 'notes:create-result');
    tk.registerRoute('note_write_ops.update_note', 'notes:update-result');
    tk.registerRoute('note_detail_ops.delete_note', 'notes:delete-result');
  }

  if (typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) { return signal === 'note_list_ops.list_notes' ? validateList(unwrap(payload)) : { ok: true }; });
    tk.registerValidator(function (payload, signal) { return signal === 'note_detail_ops.get_note' ? validateId(unwrap(payload)) : { ok: true }; });
    tk.registerValidator(function (payload, signal) { return signal === 'note_write_ops.create_note' ? validateCreate(unwrap(payload)) : { ok: true }; });
    tk.registerValidator(function (payload, signal) { return signal === 'note_write_ops.update_note' ? validateUpdate(unwrap(payload)) : { ok: true }; });
    tk.registerValidator(function (payload, signal) { return signal === 'note_detail_ops.delete_note' ? validateId(unwrap(payload)) : { ok: true }; });
  }
})();
