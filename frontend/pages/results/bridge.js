(function () {
  var pollTimer = null;

  function stopPolling() {
    if (pollTimer) {
      clearInterval(pollTimer);
      pollTimer = null;
    }
  }

  function roomPath(template) {
    return template.replace(':room_id', encodeURIComponent(tk.getState('room_id')));
  }

  function buildHeaders(hasBody) {
    var headers = { 'X-Session-Token': tk.getState('session_token') };
    if (hasBody) headers['Content-Type'] = 'application/json';
    return headers;
  }

  function isFinalized(data) {
    var room = data && data.room ? data.room : {};
    var finalization = data ? data.finalization : null;
    return finalization!=null || room.phase==='finalized'||room.phase==='closed'||room.status==='finalized'||room.status==='closed';
  }

  function emitError(source, data, status) {
    var message = (data && data.error) || (data && data.message) || ('Request failed ' + status);
    tk.emit('results:error', { message: message, source: source });
    tk.emit('sh-toast', { message: message, type: 'error' });
  }

  async function parseResponse(response) {
    var text = '';
    try { text = await response.text(); } catch (e) { text = ''; }
    var data = null;
    if (text) {
      try { data = JSON.parse(text); } catch (e) { data = null; }
    }
    if (!data || typeof data !== 'object') {
      var ct = null;
      try { ct = response.headers && response.headers.get ? response.headers.get('content-type') : null; } catch (e) { ct = null; }
      data = { body: text || undefined, text: text || undefined, content_type: ct || undefined };
      if (text) {
        try {
          var parsed = JSON.parse(text);
          if (parsed && typeof parsed === 'object') data = parsed;
        } catch (e) {}
      }
    }
    return data;
  }

  function applyStateSideEffects(data) {
    var room = data && data.room ? data.room : null;
    var participant = data && data.participant ? data.participant : null;
    if (room && room.phase !== undefined && room.phase !== null) tk.setState('phase', room.phase);
    if (room && room.expires_at !== undefined && room.expires_at !== null) tk.setState('expires_at', room.expires_at);
    if (room && room.join_code !== undefined && room.join_code !== null) tk.setState('join_code', room.join_code);
    if (participant && participant.role !== undefined && participant.role !== null) tk.setState('role', participant.role);
  }

  async function loadState() {
    var response;
    var data;
    try {
      response = await fetch(roomPath('/api/rooms/:room_id/state'), { method: 'GET', headers: buildHeaders(false) });
      data = await parseResponse(response);
    } catch (e) {
      emitError('get_room_state', null, 0);
      return;
    }
    if (!response.ok) {
      emitError('get_room_state', data, response.status);
      return;
    }
    applyStateSideEffects(data);
    tk.emit('sh-room-state-changed', { room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, finalization: data.finalization, participant: data.participant });
    tk.emit('results:state-loaded', { room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, finalization: data.finalization, participant: data.participant, code: data.code, message: data.message, error: data.error });
    if (isFinalized(data)) {
      stopPolling();
    } else if (!pollTimer) {
      pollTimer = setInterval(function () { loadState(); }, 2000);
    }
  }

  async function listAudit() {
    var response;
    var data;
    try {
      response = await fetch(roomPath('/api/rooms/:room_id/audit') + '?action=list_audit&room_id=' + encodeURIComponent(tk.getState('room_id')) + '&session_token=' + encodeURIComponent(tk.getState('session_token')), { method: 'GET', headers: buildHeaders(false) });
      data = await parseResponse(response);
    } catch (e) {
      emitError('list_audit', null, 0);
      return;
    }
    if (!response.ok) {
      emitError('list_audit', data, response.status);
      return;
    }
    tk.emit('results:audit-loaded', { events: data.events, audit_summary: data.audit_summary, room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, finalization: data.finalization, body: data.body, text: data.text, content_type: data.content_type, code: data.code, message: data.message, error: data.error });
  }

  async function exportRoom(format, isRetry) {
    var path = roomPath('/api/rooms/:room_id/export') + '?action=export_room&room_id=' + encodeURIComponent(tk.getState('room_id')) + '&session_token=' + encodeURIComponent(tk.getState('session_token'));
    var hasFormat = (format === 'json' || format === 'text');
    if (hasFormat && !isRetry) path += '&format=' + encodeURIComponent(format);
    var response;
    var data;
    try {
      response = await fetch(path, { method: 'GET', headers: buildHeaders(false) });
      data = await parseResponse(response);
    } catch (e) {
      if (hasFormat && !isRetry) { exportRoom(format, true); return; }
      emitError('export_room', null, 0);
      return;
    }
    var failed = !response.ok || (data && data.error && !response.ok);
    if (!response.ok && data && data.error) failed = true;
    if (failed) {
      if (hasFormat && !isRetry) { exportRoom(format, true); return; }
      emitError('export_room', data, response.status);
      return;
    }
    tk.emit('results:export-loaded', { body: data.body, text: data.text, content_type: data.content_type, format: data.format, exported_at: data.exported_at, room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, finalization: data.finalization, audit_summary: data.audit_summary, code: data.code, message: data.message, error: data.error });
  }

  async function finalizeRoom() {
    var response;
    var data;
    try {
      response = await fetch(roomPath('/api/rooms/:room_id/finalize'), { method: 'POST', headers: buildHeaders(true), body: JSON.stringify({action:'finalize_room', room_id: tk.getState('room_id'), session_token: tk.getState('session_token')}) });
      data = await parseResponse(response);
    } catch (e) {
      emitError('finalize_room', null, 0);
      return;
    }
    if (!response.ok) {
      emitError('finalize_room', data, response.status);
      return;
    }
    tk.emit('results:finalize-loaded', { room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, finalization: data.finalization, participant: data.participant, audit_summary: data.audit_summary, code: data.code, message: data.message, error: data.error });
    tk.emit('sh-room-state-changed', { room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, finalization: data.finalization, participant: data.participant });
    if (isFinalized(data)) stopPolling();
  }

  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('get_room_state', '/api/rooms/:room_id/state', {}, 'get_room_state', { method: 'GET' });
    tk.registerEndpoint('list_audit', '/api/rooms/:room_id/audit', {type:'object', required:['action'], properties:{action:{type:'string'}, room_id:{type:'string'}, session_token:{type:'string'}}}, 'list_audit', { method: 'GET' });
    tk.registerEndpoint('export_room', '/api/rooms/:room_id/export', {type:'object', required:['action'], properties:{action:{type:'string'}, room_id:{type:'string'}, session_token:{type:'string'}, format:{type:'string'}}}, 'export_room', { method: 'GET' });
    tk.registerEndpoint('finalize_room', '/api/rooms/:room_id/finalize', {type:'object', required:['action'], properties:{action:{type:'string'}, room_id:{type:'string'}, session_token:{type:'string'}}}, 'finalize_room', { method: 'POST' });
  }
  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('results:load', 'get_room_state');
    tk.registerRoute('results:list-audit', 'list_audit');
    tk.registerRoute('results:export', 'export_room');
    tk.registerRoute('results:finalize', 'finalize_room');
  }
  if (typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) {
      if (signal === 'results:export' && payload && payload.format !== undefined && payload.format !== 'json' && payload.format !== 'text') {
        return { ok: false, error: 'format must be json or text' };
      }
      return { ok: true };
    });
  }

  tk.listen('results:load', function () { stopPolling(); loadState(); });
  tk.listen('results:list-audit', function () { listAudit(); });
  tk.listen('results:export', function (payload) { var format = payload && payload.format ? payload.format : undefined; exportRoom(format, false); });
  tk.listen('results:finalize', function () { finalizeRoom(); });

  if (typeof window !== 'undefined' && window.addEventListener) {
    window.addEventListener('beforeunload', stopPolling);
  }
})();
