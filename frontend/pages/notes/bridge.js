// pages/notes/bridge.js - notes page bridge (document events -> fetch -> document events)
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
  function errMsg(e) { return (e && e.message) ? String(e.message) : String(e || 'Request failed'); }

  function validateList(payload) {
    if (payload.pinned !== undefined && payload.pinned !== null && payload.pinned !== '') {
      var p = String(payload.pinned).toLowerCase();
      if (p !== 'true' && p !== 'false') return { ok: false, error: 'pinned must be true or false' };
    }
    if (payload.page !== undefined && payload.page !== null && payload.page !== '') {
      var n = Number(payload.page);
      if (!Number.isInteger(n) || n < 1) return { ok: false, error: 'page must be an integer >= 1' };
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

  window.__notesBridgeRegistered = window.__notesBridgeRegistered || {};
  if (!window.__notesBridgeRegistered['endpoint:note_list_ops.list_notes']) { window.__notesBridgeRegistered['endpoint:note_list_ops.list_notes'] = true; if (tk && typeof tk.registerEndpoint === 'function') { try { tk.registerEndpoint('note_list_ops.list_notes', '/api/notes', { q: 'string?', tag: 'string?', pinned: 'any?', page: 'any?' }, 'notes:list-result', { method: 'GET' }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['endpoint:note_detail_ops.get_note']) { window.__notesBridgeRegistered['endpoint:note_detail_ops.get_note'] = true; if (tk && typeof tk.registerEndpoint === 'function') { try { tk.registerEndpoint('note_detail_ops.get_note', '/api/notes/{id}', { id: 'int' }, 'notes:detail-result', { method: 'GET' }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['endpoint:note_write_ops.create_note']) { window.__notesBridgeRegistered['endpoint:note_write_ops.create_note'] = true; if (tk && typeof tk.registerEndpoint === 'function') { try { tk.registerEndpoint('note_write_ops.create_note', '/api/notes', { title: 'string', body: 'string?', pinned: 'boolean?', tags: 'list?' }, 'notes:create-result', { method: 'POST' }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['endpoint:note_write_ops.update_note']) { window.__notesBridgeRegistered['endpoint:note_write_ops.update_note'] = true; if (tk && typeof tk.registerEndpoint === 'function') { try { tk.registerEndpoint('note_write_ops.update_note', '/api/notes/{id}', { id: 'int', title: 'string?', body: 'string?', pinned: 'boolean?', tags: 'list?' }, 'notes:update-result', { method: 'PUT' }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['endpoint:note_detail_ops.delete_note']) { window.__notesBridgeRegistered['endpoint:note_detail_ops.delete_note'] = true; if (tk && typeof tk.registerEndpoint === 'function') { try { tk.registerEndpoint('note_detail_ops.delete_note', '/api/notes/{id}', { id: 'int' }, 'notes:delete-result', { method: 'DELETE' }); } catch (e) {} } }

  if (!window.__notesBridgeRegistered['route:note_list_ops.list_notes']) { window.__notesBridgeRegistered['route:note_list_ops.list_notes'] = true; if (tk && typeof tk.registerRoute === 'function') { try { tk.registerRoute('note_list_ops.list_notes', 'notes:list-result'); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['route:note_detail_ops.get_note']) { window.__notesBridgeRegistered['route:note_detail_ops.get_note'] = true; if (tk && typeof tk.registerRoute === 'function') { try { tk.registerRoute('note_detail_ops.get_note', 'notes:detail-result'); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['route:note_write_ops.create_note']) { window.__notesBridgeRegistered['route:note_write_ops.create_note'] = true; if (tk && typeof tk.registerRoute === 'function') { try { tk.registerRoute('note_write_ops.create_note', 'notes:create-result'); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['route:note_write_ops.update_note']) { window.__notesBridgeRegistered['route:note_write_ops.update_note'] = true; if (tk && typeof tk.registerRoute === 'function') { try { tk.registerRoute('note_write_ops.update_note', 'notes:update-result'); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['route:note_detail_ops.delete_note']) { window.__notesBridgeRegistered['route:note_detail_ops.delete_note'] = true; if (tk && typeof tk.registerRoute === 'function') { try { tk.registerRoute('note_detail_ops.delete_note', 'notes:delete-result'); } catch (e) {} } }

  if (!window.__notesBridgeRegistered['validator:note_list_ops.list_notes']) { window.__notesBridgeRegistered['validator:note_list_ops.list_notes'] = true; if (tk && typeof tk.registerValidator === 'function') { try { tk.registerValidator(function (payload, signal) { return signal === 'note_list_ops.list_notes' ? validateList(unwrap(payload)) : { ok: true }; }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['validator:note_detail_ops.get_note']) { window.__notesBridgeRegistered['validator:note_detail_ops.get_note'] = true; if (tk && typeof tk.registerValidator === 'function') { try { tk.registerValidator(function (payload, signal) { return signal === 'note_detail_ops.get_note' ? validateId(unwrap(payload)) : { ok: true }; }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['validator:note_write_ops.create_note']) { window.__notesBridgeRegistered['validator:note_write_ops.create_note'] = true; if (tk && typeof tk.registerValidator === 'function') { try { tk.registerValidator(function (payload, signal) { return signal === 'note_write_ops.create_note' ? validateCreate(unwrap(payload)) : { ok: true }; }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['validator:note_write_ops.update_note']) { window.__notesBridgeRegistered['validator:note_write_ops.update_note'] = true; if (tk && typeof tk.registerValidator === 'function') { try { tk.registerValidator(function (payload, signal) { return signal === 'note_write_ops.update_note' ? validateUpdate(unwrap(payload)) : { ok: true }; }); } catch (e) {} } }
  if (!window.__notesBridgeRegistered['validator:note_detail_ops.delete_note']) { window.__notesBridgeRegistered['validator:note_detail_ops.delete_note'] = true; if (tk && typeof tk.registerValidator === 'function') { try { tk.registerValidator(function (payload, signal) { return signal === 'note_detail_ops.delete_note' ? validateId(unwrap(payload)) : { ok: true }; }); } catch (e) {} } }

  async function request(url, options) {
    var res = await fetch(url, options);
    var data = {};
    try { data = await res.json(); } catch (e) { data = {}; }
    if (!data || typeof data !== 'object') data = {};
    var rawData = data;
    data = unwrap(data);
    var statusCode = (typeof data.status_code === 'number') ? data.status_code : res.status;
    var error = data.error || (typeof rawData.detail === 'string' ? rawData.detail : undefined) || (!res.ok ? (data.message || res.statusText || 'Request failed') : undefined);
    return { data: data, status_code: statusCode, error: error };
  }

  function emit(name, detail) {
    document.dispatchEvent(new CustomEvent(name, { detail: detail, bubbles: true, composed: true }));
  }
  function on(signal, handler) {
    window.__notesBridgeRegistered = window.__notesBridgeRegistered || {};
    var key = 'listener:' + signal;
    if (window.__notesBridgeRegistered[key]) return;
    window.__notesBridgeRegistered[key] = true;
    document.addEventListener(signal, function (event) { handler((event && event.detail) || {}); });
  }

  on('note_list_ops.list_notes', async function (raw) {
    var payload = unwrap(raw);
    var v = validateList(payload);
    if (!v.ok) { emit('notes:list-result', { items: [], page: 1, page_size: 50, pages: 1, total: 0, status_code: 400, error: v.error }); return; }
    try {
      var params = new URLSearchParams();
      ['q', 'tag', 'pinned', 'page'].forEach(function (k) {
        var val = payload[k];
        if (val !== undefined && val !== null && val !== '') params.set(k, String(val));
      });
      var qs = params.toString();
      var r = await request('/api/notes' + (qs ? '?' + qs : ''), { method: 'GET' });
      var listDetail = {
        items: (Array.isArray(r.data.items) ? r.data.items : (Array.isArray(r.data.notes) ? r.data.notes : (Array.isArray(r.data.records) ? r.data.records : []))),
        page: (typeof r.data.page === 'number' ? r.data.page : 1),
        page_size: (typeof r.data.page_size === 'number' ? r.data.page_size : 50),
        pages: (typeof r.data.pages === 'number' ? r.data.pages : 1),
        total: (typeof r.data.total === 'number' ? r.data.total : 0),
        status_code: r.status_code,
        error: r.error
      };
      if (r.data.notes !== undefined) listDetail.notes = r.data.notes;
      if (r.data.records !== undefined) listDetail.records = r.data.records;
      emit('notes:list-result', listDetail);
    } catch (e) {
      emit('notes:list-result', { items: [], page: 1, page_size: 50, pages: 1, total: 0, status_code: 0, error: errMsg(e) });
    }
  });

  on('note_detail_ops.get_note', async function (raw) {
    var payload = unwrap(raw);
    var v = validateId(payload);
    if (!v.ok) { emit('notes:detail-result', { note: undefined, status_code: 400, error: v.error }); return; }
    try {
      var r = await request('/api/notes/' + encodeURIComponent(payload.id), { method: 'GET' });
      emit('notes:detail-result', { note: r.data.note, status_code: r.status_code, error: r.error });
    } catch (e) {
      emit('notes:detail-result', { note: undefined, status_code: 0, error: errMsg(e) });
    }
  });

  on('note_write_ops.create_note', async function (raw) {
    var payload = unwrap(raw);
    var v = validateCreate(payload);
    if (!v.ok) { emit('notes:create-result', { note: undefined, status_code: 400, error: v.error }); return; }
    try {
      var body = {};
      ['title', 'body', 'tags', 'pinned'].forEach(function (k) { if (payload[k] !== undefined) body[k] = payload[k]; });
      var r = await request('/api/notes', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      emit('notes:create-result', { note: r.data.note, status_code: r.status_code, error: r.error });
    } catch (e) {
      emit('notes:create-result', { note: undefined, status_code: 0, error: errMsg(e) });
    }
  });

  on('note_write_ops.update_note', async function (raw) {
    var payload = unwrap(raw);
    var v = validateUpdate(payload);
    if (!v.ok) { emit('notes:update-result', { note: undefined, status_code: 400, error: v.error }); return; }
    try {
      var body = {};
      ['title', 'body', 'tags', 'pinned'].forEach(function (k) { if (payload[k] !== undefined) body[k] = payload[k]; });
      var r = await request('/api/notes/' + encodeURIComponent(payload.id), { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      emit('notes:update-result', { note: r.data.note, status_code: r.status_code, error: r.error });
    } catch (e) {
      emit('notes:update-result', { note: undefined, status_code: 0, error: errMsg(e) });
    }
  });

  on('note_detail_ops.delete_note', async function (raw) {
    var payload = unwrap(raw);
    var v = validateId(payload);
    if (!v.ok) { emit('notes:delete-result', { deleted: false, id: payload.id, status_code: 400, error: v.error }); return; }
    try {
      var r = await request('/api/notes/' + encodeURIComponent(payload.id), { method: 'DELETE' });
      emit('notes:delete-result', {
        deleted: (r.data.deleted !== undefined ? r.data.deleted : false),
        id: (r.data.id !== undefined ? r.data.id : payload.id),
        status_code: r.status_code,
        error: r.error
      });
    } catch (e) {
      emit('notes:delete-result', { deleted: false, id: payload.id, status_code: 0, error: errMsg(e) });
    }
  });
})();
