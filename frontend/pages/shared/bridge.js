(function () {
  var tk = (typeof window !== 'undefined' && (window.tk || window.TitanKron)) || {};
  if (typeof tk.registerEndpoint !== 'function') return;

  function stored(key) {
    try { return localStorage.getItem(key) || sessionStorage.getItem(key) || ''; } catch (e) { return ''; }
  }
  function toast(message) {
    try {
      window.dispatchEvent(new CustomEvent('sh-toast', { detail: { message: String(message), type: 'error' } }));
    } catch (e) {}
  }
  function fail(message) { toast(message); return { ok: false, error: message, message: message }; }
  function isNonEmptyString(v) { return typeof v === 'string' && v.trim().length > 0; }
  function isPosInt(v) { var n = Number(v); return Number.isInteger(n) && n > 0; }
  function isNonNegInt(v) { var n = Number(v); return Number.isInteger(n) && n >= 0; }
  function urlValue(key) { try { var q = new URLSearchParams(window.location.search); var v = q.get(key); if (v) return v; var h = window.location.hash || ''; var m = h.match(new RegExp('[?&]' + key + '=([^&]+)')); if (m) return decodeURIComponent(m[1]); } catch (e) {} return ''; }

  var CONFIGS = {
    create_room: { route_id: 'create_room', auth: 'public', fields: ['title', 'ttl_seconds', 'capacity', 'point_budget', 'min_increment', 'display_name'] },
    join_room: { route_id: 'join_room', auth: 'public', fields: ['join_code', 'display_name', 'requested_role'] },
    get_room_state: { route_id: 'get_room_state', auth: 'required', fields: ['room_id'] },
    change_phase: { route_id: 'change_phase', auth: 'required', fields: ['room_id', 'phase_action'] },
    close_room: { route_id: 'close_room', auth: 'required', fields: ['room_id'] },
    create_item: { route_id: 'create_item', auth: 'session_token', fields: ['room_id', 'title', 'description', 'category', 'base_cost', 'max_bid'] },
    remove_item: { route_id: 'remove_item', auth: 'session_token', fields: ['room_id', 'item_id'] },
    place_bid: { route_id: 'place_bid', auth: 'session_token', fields: ['room_id', 'item_id', 'amount'] },
    cast_vote: { route_id: 'cast_vote', auth: 'session_token', fields: ['room_id', 'item_id'] },
    lock_voting: { route_id: 'lock_voting', auth: 'header:X-Session-Token', fields: ['room_id'] },
    promote_participant: { route_id: 'promote_participant', auth: 'header:X-Session-Token', fields: ['room_id', 'participant_id'] },
    finalize_room: { route_id: 'finalize_room', auth: 'header:X-Session-Token', fields: ['room_id'] },
    list_audit: { route_id: 'list_audit', auth: 'header:X-Session-Token', fields: ['room_id'] },
    export_room: { route_id: 'export_room', auth: 'header:X-Session-Token', fields: ['room_id', 'format'] }
  };

  function validate(payload, signal, cfg) {
    if (signal && signal !== cfg.route_id) return { ok: true };
    if (!payload || typeof payload !== 'object') payload = {};
    var allowed = {};
    cfg.fields.forEach(function (k) { allowed[k] = true; });
    allowed.session_token = true; allowed.headers = true; allowed.action = true;
    Object.keys(payload).forEach(function (k) { if (!allowed[k]) delete payload[k]; });

    var storedRoom = stored('room_id');
    var storedToken = stored('session_token');
    var nine = ['cast_vote', 'create_item', 'place_bid', 'remove_item', 'export_room', 'finalize_room', 'list_audit', 'lock_voting', 'promote_participant'];
    if (nine.indexOf(cfg.route_id) !== -1) {
      payload.action = cfg.route_id;
      if (!payload.room_id) payload.room_id = storedRoom || urlValue('room_id');
      if (cfg.fields.indexOf('item_id') !== -1 && !payload.item_id) payload.item_id = urlValue('item_id');
      if (cfg.fields.indexOf('participant_id') !== -1 && !payload.participant_id) payload.participant_id = urlValue('participant_id');
    }

    if (cfg.fields.indexOf('room_id') !== -1) {
      if (!payload.room_id && storedRoom) payload.room_id = storedRoom;
      if (!isNonEmptyString(payload.room_id)) return fail(cfg.route_id + ': room_id is required');
      if (storedRoom && payload.room_id !== storedRoom) return fail(cfg.route_id + ': room_id does not match stored session');
    }

    if (cfg.auth !== 'public') {
      var token = payload.session_token || (payload.headers && payload.headers['X-Session-Token']) || storedToken;
      if (!isNonEmptyString(token)) return fail(cfg.route_id + ': session_token is required');
      payload.session_token = token;
      payload.headers = Object.assign({}, payload.headers || {}, { 'X-Session-Token': token });
    }

    if (cfg.route_id === 'create_room') {
      if (!isNonEmptyString(payload.title)) return fail('create_room: title is required');
      if (!isNonEmptyString(payload.display_name)) return fail('create_room: display_name is required');
      if (payload.ttl_seconds !== undefined && payload.ttl_seconds !== null && payload.ttl_seconds !== '' && !isPosInt(payload.ttl_seconds)) return fail('create_room: ttl_seconds must be a positive integer');
      if (payload.capacity !== undefined && payload.capacity !== null && payload.capacity !== '' && !isPosInt(payload.capacity)) return fail('create_room: capacity must be a positive integer');
      if (payload.point_budget !== undefined && payload.point_budget !== null && payload.point_budget !== '' && !isPosInt(payload.point_budget)) return fail('create_room: point_budget must be a positive integer');
      if (payload.min_increment !== undefined && payload.min_increment !== null && payload.min_increment !== '' && !isPosInt(payload.min_increment)) return fail('create_room: min_increment must be a positive integer');
    }
    if (cfg.route_id === 'join_room') {
      if (!isNonEmptyString(payload.join_code)) return fail('join_room: join_code is required');
      if (!isNonEmptyString(payload.display_name)) return fail('join_room: display_name is required');
    }
    if (cfg.route_id === 'change_phase' && !isNonEmptyString(payload.phase_action)) return fail('change_phase: phase_action is required');
    if (cfg.route_id === 'create_item') {
      if (!isNonEmptyString(payload.title)) return fail('create_item: title is required');
      if (payload.base_cost !== undefined && payload.base_cost !== null && payload.base_cost !== '' && !isNonNegInt(payload.base_cost)) return fail('create_item: base_cost must be a non-negative integer');
      if (payload.max_bid !== undefined && payload.max_bid !== null && payload.max_bid !== '' && !isNonNegInt(payload.max_bid)) return fail('create_item: max_bid must be a non-negative integer');
    }
    if (cfg.route_id === 'remove_item' && !isNonEmptyString(payload.item_id)) return fail('remove_item: item_id is required');
    if (cfg.route_id === 'place_bid') {
      if (!isNonEmptyString(payload.item_id)) return fail('place_bid: item_id is required');
      if (!isPosInt(payload.amount)) return fail('place_bid: amount must be a positive integer');
    }
    if (cfg.route_id === 'cast_vote' && !isNonEmptyString(payload.item_id)) return fail('cast_vote: item_id is required');
    if (cfg.route_id === 'promote_participant' && !isNonEmptyString(payload.participant_id)) return fail('promote_participant: participant_id is required');
    if (cfg.route_id === 'export_room' && payload.format !== undefined && payload.format !== null && payload.format !== '') {
      if (payload.format !== 'json' && payload.format !== 'text') delete payload.format;
    }
    return { ok: true };
  }

  tk.registerEndpoint('create_room', '/api/rooms', { type: 'object', properties: { title: { type: 'string' }, ttl_seconds: { type: 'integer' }, capacity: { type: 'integer' }, point_budget: { type: 'integer' }, min_increment: { type: 'integer' }, display_name: { type: 'string' } }, required: ['title', 'display_name'] }, 'create_room', { method: 'POST' });
  tk.registerEndpoint('join_room', '/api/rooms/join', { type: 'object', properties: { join_code: { type: 'string' }, display_name: { type: 'string' }, requested_role: { type: 'string' } }, required: ['join_code', 'display_name'] }, 'join_room', { method: 'POST' });
  tk.registerEndpoint('get_room_state', '/api/rooms/:room_id/state', { type: 'object', properties: { room_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['room_id'] }, 'get_room_state', { method: 'GET' });
  tk.registerEndpoint('change_phase', '/api/rooms/:room_id/phase', { type: 'object', properties: { room_id: { type: 'string' }, phase_action: { type: 'string' }, session_token: { type: 'string' } }, required: ['room_id', 'phase_action'] }, 'change_phase', { method: 'POST' });
  tk.registerEndpoint('close_room', '/api/rooms/:room_id/close', { type: 'object', properties: { room_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['room_id'] }, 'close_room', { method: 'POST' });
  tk.registerEndpoint('create_item', '/api/rooms/:room_id/items', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, session_token: { type: 'string' }, title: { type: 'string' }, description: { type: 'string' }, category: { type: 'string' }, base_cost: { type: 'integer' }, max_bid: { type: 'integer' } }, required: ['action', 'room_id'] }, 'create_item', { method: 'POST' });
  tk.registerEndpoint('remove_item', '/api/rooms/:room_id/items/:item_id', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, item_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['action', 'room_id'] }, 'remove_item', { method: 'DELETE' });
  tk.registerEndpoint('place_bid', '/api/rooms/:room_id/items/:item_id/bids', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, item_id: { type: 'string' }, amount: { type: 'integer' }, session_token: { type: 'string' } }, required: ['action', 'room_id'] }, 'place_bid', { method: 'POST' });
  tk.registerEndpoint('cast_vote', '/api/rooms/:room_id/items/:item_id/votes', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, item_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['action', 'room_id'] }, 'cast_vote', { method: 'POST' });
  tk.registerEndpoint('lock_voting', '/api/rooms/:room_id/moderation/lock-voting', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['action'] }, 'lock_voting', { method: 'POST' });
  tk.registerEndpoint('promote_participant', '/api/rooms/:room_id/participants/:participant_id/promote', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, participant_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['action'] }, 'promote_participant', { method: 'POST' });
  tk.registerEndpoint('finalize_room', '/api/rooms/:room_id/finalize', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['action'] }, 'finalize_room', { method: 'POST' });
  tk.registerEndpoint('list_audit', '/api/rooms/:room_id/audit', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, session_token: { type: 'string' } }, required: ['action'] }, 'list_audit', { method: 'GET' });
  tk.registerEndpoint('export_room', '/api/rooms/:room_id/export', { type: 'object', properties: { action: { type: 'string' }, room_id: { type: 'string' }, session_token: { type: 'string' }, format: { type: 'string' } }, required: ['action'] }, 'export_room', { method: 'GET' });

  tk.registerRoute('create_room', 'create_room');
  tk.registerRoute('join_room', 'join_room');
  tk.registerRoute('get_room_state', 'get_room_state');
  tk.registerRoute('change_phase', 'change_phase');
  tk.registerRoute('close_room', 'close_room');
  tk.registerRoute('create_item', 'create_item');
  tk.registerRoute('remove_item', 'remove_item');
  tk.registerRoute('place_bid', 'place_bid');
  tk.registerRoute('cast_vote', 'cast_vote');
  tk.registerRoute('lock_voting', 'lock_voting');
  tk.registerRoute('promote_participant', 'promote_participant');
  tk.registerRoute('finalize_room', 'finalize_room');
  tk.registerRoute('list_audit', 'list_audit');
  tk.registerRoute('export_room', 'export_room');

  if (typeof tk.registerValidator === 'function') {
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.create_room); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.join_room); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.get_room_state); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.change_phase); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.close_room); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.create_item); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.remove_item); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.place_bid); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.cast_vote); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.lock_voting); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.promote_participant); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.finalize_room); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.list_audit); });
    tk.registerValidator(function (payload, signal) { return validate(payload, signal, CONFIGS.export_room); });
  }
})();
