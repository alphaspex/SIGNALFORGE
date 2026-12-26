(function () {
  'use strict';
  var tkRef = (typeof tk !== 'undefined' ? tk : (typeof window !== 'undefined' ? (window.tk || window.TitanKron) : undefined));
  if (!tkRef) return;
  var tk = tkRef;

  var createRoomSchema = {
    title: 'string',
    ttl_seconds: 'int',
    capacity: 'int',
    point_budget: 'int',
    min_increment: 'int',
    display_name: 'string'
  };
  var joinRoomSchema = {
    join_code: 'string',
    display_name: 'string',
    requested_role: 'string?'
  };

  if (typeof tk.registerEndpoint === 'function') {
    tk.registerEndpoint('create_room', '/api/rooms', createRoomSchema, 'create_room', { method: 'POST' });
    tk.registerEndpoint('join_room', '/api/rooms/join', joinRoomSchema, 'join_room', { method: 'POST' });
  }
  if (typeof tk.registerRoute === 'function') {
    tk.registerRoute('home-create-room', 'create_room');
    tk.registerRoute('home-join-room', 'join_room');
  }
  if (typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) {
      if (!payload || typeof payload !== 'object') return { ok: false, message: 'Request failed' };
      if (signal === 'home-create-room') {
        if (typeof payload.title !== 'string' || !payload.title.trim()) return { ok: false, message: 'Request failed' };
        if (typeof payload.display_name !== 'string' || !payload.display_name.trim()) return { ok: false, message: 'Request failed' };
        return { ok: true };
      }
      if (signal === 'home-join-room') {
        if (typeof payload.join_code !== 'string' || !payload.join_code.trim()) return { ok: false, message: 'Request failed' };
        if (typeof payload.display_name !== 'string' || !payload.display_name.trim()) return { ok: false, message: 'Request failed' };
        return { ok: true };
      }
      return { ok: true };
    });
  }

  function unwrapPayload(input) {
    if (!input || typeof input !== 'object') return {};
    if (input.detail && typeof input.detail === 'object') return input.detail;
    return input;
  }

  async function postJson(path, body, routeId) {
    var fetchFn = null;
    if (typeof tk.fetch === 'function') fetchFn = tk.fetch.bind(tk);
    else if (typeof tk.callEndpoint === 'function') fetchFn = null;
    else if (typeof fetch === 'function') fetchFn = fetch;
    var res;
    if (typeof tk.callEndpoint === 'function' && typeof tk.fetch !== 'function') {
      res = await tk.callEndpoint(routeId, body);
      var data1 = (res && typeof res === 'object' && res.data && typeof res.data === 'object') ? res.data : res;
      var ok1 = true;
      if (res && typeof res === 'object' && typeof res.ok === 'boolean') ok1 = res.ok;
      else if (res && typeof res === 'object' && typeof res.status === 'number') ok1 = res.status >= 200 && res.status < 300;
      return { ok: ok1, status: (res && res.status) || (ok1 ? 200 : 500), data: data1 || {} };
    }
    if (!fetchFn) throw new Error('Request failed');
    var raw = await fetchFn(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    if (!raw || typeof raw !== 'object') return { ok: false, status: 500, data: {} };
    if (typeof raw.json === 'function') {
      var parsed = {};
      try { parsed = await raw.json(); } catch (e) { parsed = {}; }
      var ok2 = typeof raw.ok === 'boolean' ? raw.ok : (typeof raw.status === 'number' ? (raw.status >= 200 && raw.status < 300) : true);
      return { ok: ok2, status: raw.status || (ok2 ? 200 : 500), data: parsed || {} };
    }
    if (typeof raw.ok === 'boolean' || typeof raw.status === 'number') {
      var data2 = (raw.data && typeof raw.data === 'object') ? raw.data : raw;
      var ok3 = typeof raw.ok === 'boolean' ? raw.ok : (raw.status >= 200 && raw.status < 300);
      return { ok: ok3, status: raw.status || (ok3 ? 200 : 500), data: data2 || {} };
    }
    return { ok: true, status: 200, data: raw };
  }

  function handleSuccess(data, source) {
    var room = (data && data.room && typeof data.room === 'object') ? data.room : {};
    var participant = (data && data.participant && typeof data.participant === 'object') ? data.participant : {};
    var extracted = {};
    var room_id = data.room_id ?? room.room_id ?? room.id;
    var join_code = data.join_code ?? room.join_code;
    var phase = data.phase ?? room.phase;
    var expires_at = data.expires_at ?? room.expires_at;
    var participant_id = data.participant_id ?? participant.participant_id ?? participant.id;
    var role = data.role ?? participant.role;
    var display_name = data.display_name ?? participant.display_name;
    var session_token = data.session_token ?? participant.session_token ?? room.session_token;
    if (room_id !== undefined && room_id !== null) extracted.room_id = room_id;
    if (join_code !== undefined && join_code !== null) extracted.join_code = join_code;
    if (participant_id !== undefined && participant_id !== null) extracted.participant_id = participant_id;
    if (session_token !== undefined && session_token !== null) extracted.session_token = session_token;
    if (role !== undefined && role !== null) extracted.role = role;
    if (phase !== undefined && phase !== null) extracted.phase = phase;
    if (expires_at !== undefined && expires_at !== null) extracted.expires_at = expires_at;
    if (display_name !== undefined && display_name !== null) extracted.display_name = display_name;
    if (typeof tk.setState === 'function') {
      if (extracted.room_id !== undefined) tk.setState('room_id', extracted.room_id);
      if (extracted.join_code !== undefined) tk.setState('join_code', extracted.join_code);
      if (extracted.participant_id !== undefined) tk.setState('participant_id', extracted.participant_id);
      if (extracted.session_token !== undefined) tk.setState('session_token', extracted.session_token);
      if (extracted.role !== undefined) tk.setState('role', extracted.role);
      if (extracted.phase !== undefined) tk.setState('phase', extracted.phase);
      if (extracted.expires_at !== undefined) tk.setState('expires_at', extracted.expires_at);
      if (extracted.display_name !== undefined) tk.setState('display_name', extracted.display_name);
    }
    if (typeof window !== 'undefined' && typeof CustomEvent !== 'undefined') {
      window.dispatchEvent(new CustomEvent('sh-session-changed', { bubbles: true, composed: true, detail: { room_id: room_id, join_code: join_code, participant_id: participant_id, role: role, phase: phase } }));
    }
    if (typeof tk.emit === 'function') tk.emit('home-room-success', { source: source });
    if (typeof window !== 'undefined' && window.location) window.location.href = '../room/room.html';
  }

  function handleError(data, source) {
    var message = (data && (data.error || data.message)) || 'Request failed';
    if (typeof tk.emit === 'function') tk.emit('home-room-error', { message: message, source: source });
  }

  async function handleCreate(input) {
    var payload = unwrapPayload(input);
    var body = {
      title: payload.title,
      ttl_seconds: payload.ttl_seconds,
      capacity: payload.capacity,
      point_budget: payload.point_budget,
      min_increment: payload.min_increment,
      display_name: payload.display_name
    };
    try {
      var result = await postJson('/api/rooms', body, 'create_room');
      var data = result.data || {};
      if (!result.ok || data.error) { handleError(data, 'create'); return; }
      handleSuccess(data, 'create');
    } catch (e) {
      handleError({}, 'create');
    }
  }

  async function handleJoin(input) {
    var payload = unwrapPayload(input);
    var body = {
      join_code: payload.join_code,
      display_name: payload.display_name
    };
    if (payload.requested_role && typeof payload.requested_role === 'string' && payload.requested_role.trim() !== '') {
      body.requested_role = payload.requested_role;
    } else if (payload.requested_role) {
      body.requested_role = payload.requested_role;
    }
    try {
      var result = await postJson('/api/rooms/join', body, 'join_room');
      var data = result.data || {};
      if (!result.ok || data.error) { handleError(data, 'join'); return; }
      handleSuccess(data, 'join');
    } catch (e) {
      handleError({}, 'join');
    }
  }

  if (typeof tk.listen === 'function') {
    tk.listen('home-create-room', handleCreate);
    tk.listen('home-join-room', handleJoin);
  }
})();
