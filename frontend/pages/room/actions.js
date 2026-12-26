(function () {
  'use strict';
  if (!tk.getState('room_id') || !tk.getState('session_token')) {
    window.location.href = '../home/home.html';
    return;
  }
  function $(id) { return document.getElementById(id); }
  function lower(v) { return String(v || '').toLowerCase(); }
  function pendingReset() {
    document.querySelectorAll('[data-tk-pending="1"]').forEach(function (el) {
      el.removeAttribute('data-tk-pending');
      el.disabled = false;
      if (el.setAttribute) { try { el.removeAttribute('loading'); } catch (e) {} }
    });
  }
  function markPending(btn) {
    if (!btn) return;
    btn.disabled = true;
    btn.setAttribute('data-tk-pending', '1');
    try { btn.setAttribute('loading', 'true'); } catch (e) {}
  }
  async function emitTracked(signal, payload, btn) {
    markPending(btn);
    try { await tk.emit(signal, payload || {}); } catch (e) { pendingReset(); }
  }
  function showToast(message, type) {
    var msg = String(message || 'Error');
    var t = $('room-toast');
    if (t) { t.setAttribute('message', msg); t.setAttribute('type', type || 'error'); }
    try { var p = tk.emit('sh-toast', { message: msg, type: type || 'error' }); if (p && p.catch) p.catch(function () {}); } catch (e) {}
  }
  function roleLower() { return lower(tk.getState('role')); }
  function phaseLower() { return lower(tk.getState('phase')); }
  function isOwner() { return roleLower() === 'owner'; }
  function isModerator() { return roleLower() === 'moderator'; }
  function isOwnerMod() { return isOwner() || isModerator(); }
  function isObserver() { return roleLower() === 'observer'; }
  function isClosed() { var p = phaseLower(); return p === 'closed' || p === 'expired'; }
  function setControl(el, allowed) {
    if (!el) return;
    var blockedAll = isObserver() || isClosed();
    if (blockedAll) { el.disabled = true; el.hidden = true; }
    else if (!allowed) { el.disabled = true; el.hidden = false; }
    else { el.disabled = false; el.hidden = false; }
  }
  function applyGating() {
    var phase = phaseLower();
    var ownerMod = isOwnerMod();
    var pc = $('phase-controls');
    if (pc) {
      pc.querySelectorAll('button[data-phase]').forEach(function (b) { setControl(b, ownerMod); });
    }
    var form = $('create-item-form');
    var canCreate = phase === 'bidding' && ownerMod;
    if (form) {
      form.querySelectorAll('input, textarea, button').forEach(function (el) { setControl(el, canCreate); });
    }
    setControl($('audit-btn'), ownerMod);
    setControl($('finalize-btn'), ownerMod);
    setControl($('close-btn'), isOwner());
    setControl($('lock-voting-btn'), phase === 'voting' && ownerMod);
    document.querySelectorAll('[id^="bid-btn-"]').forEach(function (b) { setControl(b, phase === 'bidding'); });
    document.querySelectorAll('[id^="bid-amount-"]').forEach(function (b) { setControl(b, phase === 'bidding'); });
    document.querySelectorAll('[id^="vote-btn-"]').forEach(function (b) { setControl(b, phase === 'voting'); });
    document.querySelectorAll('[id^="remove-btn-"]').forEach(function (b) { setControl(b, phase === 'bidding' && ownerMod); });
    document.querySelectorAll('[id^="promote-btn-"]').forEach(function (b) { setControl(b, isOwner()); });
  }
  function textEl(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; e.textContent = text == null ? '' : String(text); return e; }
  function renderParticipants(participants) {
    var list = $('participants-list'); if (!list) return;
    list.textContent = '';
    if (!participants || !participants.length) { list.appendChild(textEl('li', '', 'No participants yet.')); return; }
    participants.forEach(function (p) {
      var pid = p.participant_id || p.id || '';
      var name = p.display_name || p.name || p.username || pid || 'Participant';
      var role = p.role || '';
      var li = document.createElement('li');
      li.appendChild(textEl('span', '', name + (role ? ' (' + role + ')' : '')));
      if (pid) {
        var btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'room-btn'; btn.id = 'promote-btn-' + pid; btn.textContent = 'Promote';
        btn.addEventListener('click', function () { emitTracked('room:promote-participant', { participant_id: pid }, btn); });
        li.appendChild(document.createTextNode(' ')); li.appendChild(btn);
      }
      list.appendChild(li);
    });
  }
  function renderItems(items, bids) {
    var list = $('item-list'); if (!list) return;
    list.textContent = '';
    if (!items || !items.length) { list.appendChild(textEl('li', '', 'No items yet.')); return; }
    items.forEach(function (item) {
      var iid = item.item_id || item.id || '';
      var li = document.createElement('li');
      var title = item.title || item.name || iid || 'Item';
      li.appendChild(textEl('h3', '', title));
      if (item.description) li.appendChild(textEl('p', '', item.description));
      var meta = [];
      if (item.category != null) meta.push('Category: ' + item.category);
      if (item.base_cost != null) meta.push('Base cost: ' + item.base_cost);
      if (item.max_bid != null) meta.push('Max bid: ' + item.max_bid);
      var highest = item.current_highest_bid;
      if (highest == null && item.currentHighestBid != null) highest = item.currentHighestBid;
      if (highest == null && item.highest_bid != null) highest = item.highest_bid;
      if (highest != null) meta.push('Current highest bid: ' + highest);
      else if (bids && bids.length) {
        var match = bids.find(function (b) { return String(b.item_id || b.itemId || '') === String(iid); });
        if (match && match.amount != null) meta.push('Current highest bid: ' + match.amount);
        else if (match && match.bid_amount != null) meta.push('Current highest bid: ' + match.bid_amount);
      }
      if (meta.length) li.appendChild(textEl('p', '', meta.join(' \u00b7 ')));
      if (iid) {
        var input = document.createElement('input');
        input.type = 'number'; input.id = 'bid-amount-' + iid; input.className = 'room-input'; input.setAttribute('aria-label', 'Bid amount');
        var bidBtn = document.createElement('button');
        bidBtn.type = 'button'; bidBtn.className = 'room-btn'; bidBtn.id = 'bid-btn-' + iid; bidBtn.textContent = 'Place Bid';
        bidBtn.addEventListener('click', function () {
          var amt = parseInt(input.value, 10);
          if (isNaN(amt)) { showToast('Enter a valid bid amount.', 'error'); return; }
          emitTracked('room:place-bid', { item_id: iid, amount: amt }, bidBtn);
        });
        var voteBtn = document.createElement('button');
        voteBtn.type = 'button'; voteBtn.className = 'room-btn'; voteBtn.id = 'vote-btn-' + iid; voteBtn.textContent = 'Vote';
        voteBtn.addEventListener('click', function () { emitTracked('room:cast-vote', { item_id: iid }, voteBtn); });
        var removeBtn = document.createElement('button');
        removeBtn.type = 'button'; removeBtn.className = 'room-btn'; removeBtn.id = 'remove-btn-' + iid; removeBtn.textContent = 'Remove';
        removeBtn.addEventListener('click', function () { emitTracked('room:remove-item', { item_id: iid }, removeBtn); });
        li.appendChild(input); li.appendChild(document.createTextNode(' ')); li.appendChild(bidBtn); li.appendChild(document.createTextNode(' ')); li.appendChild(voteBtn); li.appendChild(document.createTextNode(' ')); li.appendChild(removeBtn);
      }
      list.appendChild(li);
    });
  }
  function renderAudit(payload) {
    var list = $('audit-list'); if (!list) return;
    list.textContent = '';
    var events = payload.events || payload.audit_summary || payload.data || [];
    if (!Array.isArray(events)) events = payload.events || [];
    if (!events.length) { list.appendChild(textEl('li', '', 'No audit events yet.')); return; }
    events.forEach(function (ev) {
      var li = document.createElement('li');
      var txt;
      if (typeof ev === 'string') txt = ev;
      else if (ev && typeof ev === 'object') {
        txt = ev.message || ev.action || ev.event || ev.type || '';
        var parts = [];
        if (ev.timestamp || ev.created_at) parts.push(ev.timestamp || ev.created_at);
        if (ev.actor || ev.participant_id || ev.user) parts.push(ev.actor || ev.participant_id || ev.user);
        if (txt) parts.push(txt);
        if (ev.details || ev.data) parts.push(typeof ev.details === 'string' ? ev.details : JSON.stringify(ev.details || ev.data));
        txt = parts.length ? parts.join(' \u2014 ') : JSON.stringify(ev);
      } else txt = String(ev);
      li.textContent = txt;
      list.appendChild(li);
    });
    if (payload.audit_summary && Array.isArray(payload.audit_summary) && payload.audit_summary !== events) {
      payload.audit_summary.forEach(function (ev) { var li = document.createElement('li'); li.textContent = typeof ev === 'string' ? ev : JSON.stringify(ev); list.appendChild(li); });
    }
  }
  function onStateLoaded(payload) {
    var data = payload || {};
    var room = data.room || (data.data && data.data.room) || {};
    var participants = data.participants || (data.data && data.data.participants) || [];
    var items = data.items || (data.data && data.data.items) || [];
    var bids = data.bids || (data.data && data.data.bids) || [];
    var votes = data.votes || (data.data && data.data.votes) || [];
    var participant = data.participant || (data.data && data.data.participant) || {};
    var phase = room.phase || data.phase || (data.data && data.data.phase) || '';
    var expiresAt = room.expires_at || data.expires_at || (data.data && data.data.expires_at) || '';
    var joinCode = room.join_code || data.join_code || (data.data && data.data.join_code) || '';
    var roomId = room.room_id || room.id || data.room_id || (data.data && data.data.room_id) || tk.getState('room_id') || '';
    var role = participant.role || data.role || (data.data && data.data.role) || '';
    var pid = participant.participant_id || participant.id || data.participant_id || '';
    if (phase) tk.setState('phase', phase);
    if (expiresAt) tk.setState('expires_at', expiresAt);
    if (joinCode) tk.setState('join_code', joinCode);
    if (role) tk.setState('role', role);
    if (roomId) tk.setState('room_id', roomId);
    if (pid) tk.setState('participant_id', pid);
    var header = $('room-header');
    if (header) {
      var title = room.title || room.name || room.room_title || data.title || '';
      if (title) header.setAttribute('room-title', String(title));
      if (joinCode) header.setAttribute('join-code', String(joinCode));
    }
    var banner = $('phase-banner'); if (banner && phase) banner.setAttribute('phase', String(phase));
    var cd = $('room-countdown'); if (cd && expiresAt) cd.setAttribute('expires-at', String(expiresAt));
    var status = $('room-status');
    if (status) status.textContent = phase ? ('Phase: ' + phase + (joinCode ? ' \u00b7 Join code: ' + joinCode : '')) : 'Loaded.';
    try { document.dispatchEvent(new CustomEvent('sh-room-state-changed', { bubbles: true, composed: true, detail: { room_id: roomId, phase: phase } })); } catch (e) {}
    renderParticipants(participants);
    renderItems(items, bids);
    pendingReset();
    applyGating();
  }
  var listenFn = (typeof tk.listen === 'function') ? tk.listen.bind(tk) : tk.on.bind(tk);
  listenFn('room:state-loaded', onStateLoaded);
  listenFn('room:mutation-success', function (payload) {
    pendingReset();
    var action = payload && payload.action;
    if (action !== 'finalize') { try { var p = tk.emit('room:load-state', {}); if (p && p.catch) p.catch(function () {}); } catch (e) {} }
    applyGating();
  });
  listenFn('room:mutation-error', function (payload) {
    pendingReset();
    showToast((payload && payload.message) || 'Operation failed.', 'error');
    applyGating();
  });
  listenFn('room:audit-loaded', function (payload) { pendingReset(); renderAudit(payload || {}); });
  listenFn('room:finalized', function () {
    pendingReset();
    var link = $('results-link'); if (link) link.hidden = false;
    window.location.href = '../results/results.html';
  });
  document.addEventListener('sh-copy-join-code', function () {
    var code = tk.getState('join_code');
    var header = $('room-header');
    if (header && code) header.setAttribute('join-code', String(code));
  });
  document.addEventListener('sh-phase-changed', function () { try { var p = tk.emit('room:load-state', {}); if (p && p.catch) p.catch(function () {}); } catch (e) {} });
  document.addEventListener('sh-countdown-tick', function (ev) {
    var d = (ev && ev.detail) || {};
    if (d.remaining_seconds != null && Number(d.remaining_seconds) <= 0) { try { var p = tk.emit('room:load-state', {}); if (p && p.catch) p.catch(function () {}); } catch (e) {} }
  });
  var pc = $('phase-controls');
  if (pc) pc.querySelectorAll('button[data-phase]').forEach(function (b) {
    b.addEventListener('click', function () { emitTracked('room:change-phase', { phase_action: b.getAttribute('data-phase') }, b); });
  });
  var form = $('create-item-form');
  if (form) form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var titleEl = $('item-title'), descEl = $('item-description'), catEl = $('item-category'), baseEl = $('item-base-cost'), maxEl = $('item-max-bid');
    var title = titleEl ? titleEl.value.trim() : '';
    if (!title) { showToast('Title is required.', 'error'); return; }
    var base = parseInt(baseEl ? baseEl.value : '', 10); if (isNaN(base)) base = 0;
    var maxb = parseInt(maxEl ? maxEl.value : '', 10); if (isNaN(maxb)) maxb = 0;
    emitTracked('room:create-item', { title: title, description: descEl ? descEl.value : '', category: catEl ? catEl.value : '', base_cost: base, max_bid: maxb }, $('create-item-btn'));
  });
  var closeBtn = $('close-btn'); if (closeBtn) closeBtn.addEventListener('click', function () { emitTracked('room:close', {}, closeBtn); });
  var lockBtn = $('lock-voting-btn'); if (lockBtn) lockBtn.addEventListener('click', function () { emitTracked('room:lock-voting', {}, lockBtn); });
  var finBtn = $('finalize-btn'); if (finBtn) finBtn.addEventListener('click', function () { emitTracked('room:finalize', {}, finBtn); });
  var auditBtn = $('audit-btn'); if (auditBtn) auditBtn.addEventListener('click', function () { emitTracked('room:list-audit', {}, auditBtn); });
  applyGating();
  try { var p0 = tk.emit('room:load-state', {}); if (p0 && p0.catch) p0.catch(function () {}); } catch (e) {}
  setInterval(function () { try { var p = tk.emit('room:load-state', {}); if (p && p.catch) p.catch(function () {}); } catch (e) {} }, 2000);
})();
