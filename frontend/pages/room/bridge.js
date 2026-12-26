(function () {
  'use strict';
  if (typeof tk === 'undefined') return;

  function sessionToken() {
    try { return tk.getState('session_token') || ''; } catch (e) { return ''; }
  }
  function roomId() {
    try { return tk.getState('room_id') || ''; } catch (e) { return ''; }
  }
  function buildUrl(template, payload) {
    var url = template;
    var freshRoomId = '';
    try { freshRoomId = tk.getState('room_id') || ''; } catch (e) { freshRoomId = ''; }
    url = url.replace(':room_id', encodeURIComponent(freshRoomId));
    if (payload && payload.item_id != null) url = url.replace(':item_id', encodeURIComponent(payload.item_id));
    if (payload && payload.participant_id != null) url = url.replace(':participant_id', encodeURIComponent(payload.participant_id));
    return url;
  }
  function suffix(signal) {
    var parts = String(signal || '').split(':');
    return parts.length > 1 ? parts.slice(1).join(':') : String(signal || '');
  }
  function emitError(action, message) {
    tk.emit('room:mutation-error', { action: action, message: message || 'Request failed' });
  }
  async function parseSafe(res) {
    try {
      var text = await res.text();
      if (!text) return {};
      try { return JSON.parse(text); } catch (e) { return {}; }
    } catch (e) { return {}; }
  }
  async function request(signal, method, template, body, payload) {
    var action = suffix(signal);
    payload = payload || {};
    var url = buildUrl(template, payload);
    var freshSessionToken = '';
    try { freshSessionToken = tk.getState('session_token') || ''; } catch (e) { freshSessionToken = ''; }
    var headers = { 'X-Session-Token': freshSessionToken };
    var options = { method: method, headers: headers };
    if (body != null) {
      headers['Content-Type'] = 'application/json';
      options.body = JSON.stringify(body);
    }
    var res;
    var data;
    try {
      res = await fetch(url, options);
      data = await parseSafe(res);
    } catch (err) {
      emitError(action, (err && err.message) || 'Request failed');
      return null;
    }
    if (!res.ok) {
      emitError(action, (data && data.error) || res.statusText || ('HTTP ' + res.status));
      return null;
    }
    if (data && data.error) {
      emitError(action, data.error);
      return null;
    }
    return data;
  }

  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('get_room_state', '/api/rooms/:room_id/state', {}, 'get_room_state', { method: 'GET' });
    tk.registerEndpoint('change_phase', '/api/rooms/:room_id/phase', { phase_action: 'string', session_token: 'string' }, 'change_phase', { method: 'POST' });
    tk.registerEndpoint('close_room', '/api/rooms/:room_id/close', { session_token: 'string' }, 'close_room', { method: 'POST' });
    tk.registerEndpoint('create_item', '/api/rooms/:room_id/items', { action: 'string', room_id: 'string', session_token: 'string?', title: 'string?', description: 'string?', category: 'string?', base_cost: 'int?', max_bid: 'int?' }, 'create_item', { method: 'POST' });
    tk.registerEndpoint('remove_item', '/api/rooms/:room_id/items/:item_id', { action: 'string', room_id: 'string', item_id: 'string?', session_token: 'string?' }, 'remove_item', { method: 'DELETE' });
    tk.registerEndpoint('place_bid', '/api/rooms/:room_id/items/:item_id/bids', { action: 'string', room_id: 'string', item_id: 'string?', amount: 'int?', session_token: 'string?' }, 'place_bid', { method: 'POST' });
    tk.registerEndpoint('cast_vote', '/api/rooms/:room_id/items/:item_id/votes', { action: 'string', room_id: 'string', item_id: 'string?', session_token: 'string?' }, 'cast_vote', { method: 'POST' });
    tk.registerEndpoint('lock_voting', '/api/rooms/:room_id/moderation/lock-voting', { action: 'string', room_id: 'string?', session_token: 'string?' }, 'lock_voting', { method: 'POST' });
    tk.registerEndpoint('promote_participant', '/api/rooms/:room_id/participants/:participant_id/promote', { action: 'string', room_id: 'string?', participant_id: 'string?', session_token: 'string?' }, 'promote_participant', { method: 'POST' });
    tk.registerEndpoint('finalize_room', '/api/rooms/:room_id/finalize', { action: 'string', room_id: 'string?', session_token: 'string?' }, 'finalize_room', { method: 'POST' });
    tk.registerEndpoint('list_audit', '/api/rooms/:room_id/audit', { action: 'string', room_id: 'string?', session_token: 'string?' }, 'list_audit', { method: 'GET' });
  }
  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('room:load-state', 'get_room_state');
    tk.registerRoute('room:change-phase', 'change_phase');
    tk.registerRoute('room:close', 'close_room');
    tk.registerRoute('room:create-item', 'create_item');
    tk.registerRoute('room:remove-item', 'remove_item');
    tk.registerRoute('room:place-bid', 'place_bid');
    tk.registerRoute('room:cast-vote', 'cast_vote');
    tk.registerRoute('room:lock-voting', 'lock_voting');
    tk.registerRoute('room:promote-participant', 'promote_participant');
    tk.registerRoute('room:finalize', 'finalize_room');
    tk.registerRoute('room:list-audit', 'list_audit');
  }
  if (typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) {
      payload = payload || {};
      if (signal === 'room:create-item') {
        if (!payload.title) return { ok: false, message: 'title is required' };
      }
      if (signal === 'room:change-phase') {
        if (!payload.phase_action) return { ok: false, message: 'phase_action is required' };
      }
      if (signal === 'room:place-bid') {
        if (!payload.item_id) return { ok: false, message: 'item_id is required' };
        if (payload.amount == null || isNaN(Number(payload.amount))) return { ok: false, message: 'amount must be an integer' };
      }
      if (signal === 'room:remove-item' || signal === 'room:cast-vote') {
        if (!payload.item_id) return { ok: false, message: 'item_id is required' };
      }
      if (signal === 'room:promote-participant') {
        if (!payload.participant_id) return { ok: false, message: 'participant_id is required' };
      }
      return { ok: true };
    });
  }

  tk.listen('room:load-state', async function (payload) {
    payload = payload || {};
    var data = await request('room:load-state', 'GET', '/api/rooms/:room_id/state', null, payload);
    if (data == null) return;
    tk.emit('room:state-loaded', { room: data.room, participants: data.participants, items: data.items, bids: data.bids, votes: data.votes, participant: data.participant });
  });

  tk.listen('room:change-phase', async function (payload) {
    payload = payload || {};
    var data = await request('room:change-phase', 'POST', '/api/rooms/:room_id/phase', { phase_action: payload.phase_action, session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'change-phase', data: data });
  });

  tk.listen('room:close', async function (payload) {
    payload = payload || {};
    var data = await request('room:close', 'POST', '/api/rooms/:room_id/close', { session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'close', data: data });
  });

  tk.listen('room:create-item', async function (payload) {
    payload = payload || {};
    var data = await request('room:create-item', 'POST', '/api/rooms/:room_id/items', { action: 'create_item', room_id: roomId(), session_token: sessionToken(), title: payload.title, description: payload.description, category: payload.category, base_cost: payload.base_cost, max_bid: payload.max_bid }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'create-item', data: data });
  });

  tk.listen('room:remove-item', async function (payload) {
    payload = payload || {};
    var data = await request('room:remove-item', 'DELETE', '/api/rooms/:room_id/items/:item_id', { action: 'remove_item', room_id: roomId(), item_id: payload.item_id, session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'remove-item', data: data });
  });

  tk.listen('room:place-bid', async function (payload) {
    payload = payload || {};
    var data = await request('room:place-bid', 'POST', '/api/rooms/:room_id/items/:item_id/bids', { action: 'place_bid', room_id: roomId(), item_id: payload.item_id, amount: payload.amount, session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'place-bid', data: data });
  });

  tk.listen('room:cast-vote', async function (payload) {
    payload = payload || {};
    var data = await request('room:cast-vote', 'POST', '/api/rooms/:room_id/items/:item_id/votes', { action: 'cast_vote', room_id: roomId(), item_id: payload.item_id, session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'cast-vote', data: data });
  });

  tk.listen('room:lock-voting', async function (payload) {
    payload = payload || {};
    var data = await request('room:lock-voting', 'POST', '/api/rooms/:room_id/moderation/lock-voting', { action: 'lock_voting', room_id: roomId(), session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'lock-voting', data: data });
  });

  tk.listen('room:promote-participant', async function (payload) {
    payload = payload || {};
    var data = await request('room:promote-participant', 'POST', '/api/rooms/:room_id/participants/:participant_id/promote', { action: 'promote_participant', room_id: roomId(), participant_id: payload.participant_id, session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:mutation-success', { action: 'promote-participant', data: data });
  });

  tk.listen('room:finalize', async function (payload) {
    payload = payload || {};
    var data = await request('room:finalize', 'POST', '/api/rooms/:room_id/finalize', { action: 'finalize_room', room_id: roomId(), session_token: sessionToken() }, payload);
    if (data == null) return;
    tk.emit('room:finalized', { data: data });
    tk.emit('room:mutation-success', { action: 'finalize', data: data });
  });

  tk.listen('room:list-audit', async function (payload) {
    payload = payload || {};
    var auditPayload = { action: 'list_audit', room_id: roomId(), session_token: sessionToken() };
    var data = await request('room:list-audit', 'GET', '/api/rooms/:room_id/audit', null, auditPayload);
    if (data == null) return;
    tk.emit('room:audit-loaded', { events: data.events, audit_summary: data.audit_summary, data: data });
  });
})();
