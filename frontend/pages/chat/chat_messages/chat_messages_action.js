// >>> initChatMessages
function initChatMessages(ctx) { return (
(ctx) => {
  ctx.declareSignal('CHAT_MESSAGE_SENT', { text: 'string' }, 'request to send a chat message');
  ctx.state = ctx.state || {};
  ctx.state._typingTimers = ctx.state._typingTimers || [];
  ctx.state._msgSeq = ctx.state._msgSeq || 0;

  // ASSUMPTION: emitting CHAT_MESSAGE_SENT from chat_messages is allowed on the signal bus.
  // If the bus forbids self-emit, chip clicks fall back to directly invoking the local send handler (no duplicated logic).
  async function q(method) {
    try { const r = await ctx.shapeQuery('chat_messages', method); return r && r.element ? r.element : r; }
    catch (e) { return null; }
  }
  function clearTimers() {
    (ctx.state._typingTimers || []).forEach((t) => { try { clearTimeout(t); } catch (e) {} });
    ctx.state._typingTimers = [];
    try {
      const list = document.getElementById('messages-list');
      const typing = list ? list.querySelector('[data-typing="true"]') : null;
      if (typing && typing.parentNode) typing.parentNode.removeChild(typing);
    } catch (e) {}
  }
  function safeText(t) { return String(t == null ? '' : t); }
  function scrollBottom() {
    try { ctx.shapeQuery('chat_messages', 'scrollToBottom'); } catch (e) {}
    try { const sc = document.getElementById('messages-scroll'); if (sc) sc.scrollTop = sc.scrollHeight; } catch (e) {}
  }
  function appendUserBubble(text) {
    const list = document.getElementById('messages-list');
    if (!list) return null;
    const wrap = document.createElement('div');
    wrap.setAttribute('style', 'display:flex;justify-content:flex-end;width:100%;margin:8px 0;');
    const b = document.createElement('div');
    b.setAttribute('data-role', 'user-message');
    b.setAttribute('style', 'background:#f4f4f4;border-radius:24px;max-width:75%;padding:10px 16px;white-space:pre-wrap;word-break:break-word;text-align:left;');
    b.textContent = safeText(text);
    wrap.appendChild(b);
    list.appendChild(wrap);
    return wrap;
  }
  function cannedReplyFor(text) {
    const t = safeText(text);
    return 'You said: "' + t.slice(0, 300) + '" \u2014 here\u0027s a helpful response. ' +
      'I reviewed your prompt and prepared a concise answer you can iterate on. ' +
      'Ask a follow-up or pick a suggestion to keep exploring.';
  }
  function appendAssistant(text) {
    const list = document.getElementById('messages-list');
    if (!list) return null;
    const wrap = document.createElement('div');
    wrap.setAttribute('data-role', 'assistant-message');
    wrap.setAttribute('style', 'display:flex;gap:8px;width:100%;margin:8px 0;align-items:flex-start;');
    const av = document.createElement('div');
    av.setAttribute('data-role', 'assistant-avatar');
    av.setAttribute('style', 'width:24px;height:24px;border-radius:50%;background:#111;color:#fff;font-size:12px;display:flex;align-items:center;justify-content:center;flex-shrink:0;');
    av.textContent = '\u2726';
    const body = document.createElement('div');
    body.setAttribute('style', 'flex:1;min-width:0;');
    const p = document.createElement('div');
    p.setAttribute('data-role', 'assistant-text');
    p.setAttribute('style', 'text-align:left;width:100%;white-space:pre-wrap;word-break:break-word;');
    p.textContent = safeText(text);
    const row = document.createElement('div');
    row.setAttribute('data-role', 'assistant-actions');
    row.setAttribute('style', 'display:flex;gap:4px;margin-top:6px;');
    const mkBtn = (label, action) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.setAttribute('data-action', action);
      btn.setAttribute('style', 'border:1px solid #e2e2e2;background:#fff;border-radius:8px;padding:2px 8px;font-size:12px;cursor:pointer;');
      btn.textContent = label;
      return btn;
    };
    const copyBtn = mkBtn('copy', 'copy');
    const upBtn = mkBtn('\uD83D\uDC4D', 'thumbs-up');
    const downBtn = mkBtn('\uD83D\uDC4E', 'thumbs-down');
    const regenBtn = mkBtn('regenerate', 'regenerate');
    copyBtn.addEventListener('click', () => {
      const val = p.textContent;
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(val).catch(() => {}); }
      } catch (e) {}
      copyBtn.textContent = 'copied';
      setTimeout(() => { copyBtn.textContent = 'copy'; }, 1200);
    });
    upBtn.addEventListener('click', () => {
      const active = upBtn.getAttribute('data-active') === 'true';
      upBtn.setAttribute('data-active', String(!active));
      downBtn.setAttribute('data-active', 'false');
      upBtn.style.background = !active ? '#e8f0fe' : '#fff';
      downBtn.style.background = '#fff';
    });
    downBtn.addEventListener('click', () => {
      const active = downBtn.getAttribute('data-active') === 'true';
      downBtn.setAttribute('data-active', String(!active));
      upBtn.setAttribute('data-active', 'false');
      downBtn.style.background = !active ? '#fdecea' : '#fff';
      upBtn.style.background = '#fff';
    });
    regenBtn.addEventListener('click', () => {
      showTypingThenReply(safeText(ctx.state._lastUserText || text), wrap);
    });
    row.appendChild(copyBtn); row.appendChild(upBtn); row.appendChild(downBtn); row.appendChild(regenBtn);
    body.appendChild(p); body.appendChild(row);
    wrap.appendChild(av); wrap.appendChild(body);
    list.appendChild(wrap);
    return wrap;
  }
  function showTypingThenReply(userText, replaceNode) {
    const list = document.getElementById('messages-list');
    if (!list) return;
    let typing = document.createElement('div');
    typing.setAttribute('data-typing', 'true');
    typing.setAttribute('style', 'display:flex;gap:8px;align-items:center;margin:8px 0;');
    typing.innerHTML = '<div style="width:24px;height:24px;border-radius:50%;background:#111;color:#fff;font-size:12px;display:flex;align-items:center;justify-content:center;">\u2726</div><div style="display:flex;gap:4px;"><span style="width:6px;height:6px;border-radius:50%;background:#999;display:inline-block;"></span><span style="width:6px;height:6px;border-radius:50%;background:#999;display:inline-block;"></span><span style="width:6px;height:6px;border-radius:50%;background:#999;display:inline-block;"></span></div>';
    if (replaceNode && replaceNode.parentNode === list) { list.insertBefore(typing, replaceNode); list.removeChild(replaceNode); }
    else { list.appendChild(typing); }
    scrollBottom();
    const delay = 400 + Math.floor(Math.random() * 300);
    const id = setTimeout(() => {
      try { if (typing.parentNode === list) list.removeChild(typing); } catch (e) {}
      appendAssistant(cannedReplyFor(userText));
      scrollBottom();
    }, delay);
    ctx.state._typingTimers.push(id);
  }
  async function handleSend(text) {
    const t = safeText(text);
    if (!t.trim()) return;
    ctx.state._lastUserText = t;
    try { await ctx.shapeQuery('chat_messages', 'hideEmptyState'); } catch (e) {}
    try { const es = document.getElementById('messages-empty-state'); if (es) es.style.display = 'none'; } catch (e) {}
    appendUserBubble(t);
    scrollBottom();
    showTypingThenReply(t, null);
  }
  async function handleNewChat() {
    clearTimers();
    try { const list = document.getElementById('messages-list'); if (list) list.innerHTML = ''; } catch (e) {}
    try { await ctx.shapeQuery('chat_messages', 'showEmptyState'); } catch (e) {}
    try { const es = document.getElementById('messages-empty-state'); if (es) es.style.display = ''; } catch (e) {}
    try { const sc = document.getElementById('messages-scroll'); if (sc) sc.scrollTop = 0; } catch (e) {}
  }
  async function handleSelectChat(title) {
    clearTimers();
    const label = safeText(title) || 'this chat';
    try { const list = document.getElementById('messages-list'); if (list) list.innerHTML = ''; } catch (e) {}
    try { await ctx.shapeQuery('chat_messages', 'hideEmptyState'); } catch (e) {}
    try { const es = document.getElementById('messages-empty-state'); if (es) es.style.display = 'none'; } catch (e) {}
    appendUserBubble('Show me: ' + label);
    appendAssistant('Here is a sample recap for "' + label.slice(0, 200) + '." This conversation covers key points and next steps. Ask anything to continue.');
    scrollBottom();
  }
  ctx.state._sendMessage = handleSend;
  ctx.state._clearAll = handleNewChat;
  ctx.state._selectChat = handleSelectChat;
  const sub = (name, fn) => {
    try { if (ctx.onSignal) { ctx.onSignal(name, fn); return; } } catch (e) {}
    try { if (ctx.subscribe) { ctx.subscribe(name, fn); return; } } catch (e) {}
    try { if (ctx.bus && ctx.bus.on) { ctx.bus.on(name, fn); return; } } catch (e) {}
  };
  sub('CHAT_MESSAGE_SENT', (payload) => handleSend(payload && payload.text));
  sub('CHAT_NEW_CHAT', () => handleNewChat());
  sub('CHAT_SELECT_CHAT', (payload) => handleSelectChat(payload && payload.title));
  function wireChips() {
    const root = document.getElementById('chat-messages');
    if (root && !root.getAttribute('data-chips-wired')) {
      root.setAttribute('data-chips-wired', 'true');
      root.addEventListener('click', (ev) => {
        const el = ev.target && ev.target.closest ? ev.target.closest('[data-chip], [data-suggestion]') : null;
        if (!el || !root.contains(el)) return;
        const chipText = (el.getAttribute('data-text') || el.textContent || '').trim();
        if (!chipText) return;
        let emitted = false;
        try { const r = ctx.emit('CHAT_MESSAGE_SENT', { text: chipText }); if (r && typeof r.catch === 'function') r.catch(() => {}); emitted = true; }
        catch (e) { emitted = false; }
        if (!emitted) { handleSend(chipText); }
      });
    }
    try {
      const maybe = q('getChips');
      if (maybe && typeof maybe.then === 'function') { maybe.then((chips) => {
        const arr = Array.isArray(chips) ? chips : (chips ? [chips] : []);
        arr.forEach((c) => {
          if (!c || c.getAttribute('data-chip-wired')) return;
          c.setAttribute('data-chip-wired', 'true');
          c.addEventListener('click', () => {
            const t = (c.getAttribute('data-text') || c.textContent || '').trim();
            if (!t) return;
            try { const r = ctx.emit('CHAT_MESSAGE_SENT', { text: t }); if (r && typeof r.catch === 'function') r.catch(() => {}); }
            catch (e) { handleSend(t); }
          });
        });
      }).catch(() => {}); }
    } catch (e) {}
  }
  wireChips();
}
)(ctx); }
// <<< initChatMessages

// >>> appendUserMessage
function appendUserMessage(ctx) { return (
(ctx, text) => {
  const t = String(text == null ? '' : text);
  if (!t.trim()) return false;
  if (ctx.state && typeof ctx.state._sendMessage === 'function') { ctx.state._sendMessage(t); return true; }
  try {
    ctx.shapeQuery('chat_messages', 'hideEmptyState');
  } catch (e) {}
  try {
    const es = document.getElementById('messages-empty-state');
    if (es) es.style.display = 'none';
    const list = document.getElementById('messages-list');
    if (!list) return false;
    const wrap = document.createElement('div');
    wrap.setAttribute('style', 'display:flex;justify-content:flex-end;width:100%;margin:8px 0;');
    const b = document.createElement('div');
    b.setAttribute('data-role', 'user-message');
    b.setAttribute('style', 'background:#f4f4f4;border-radius:24px;max-width:75%;padding:10px 16px;white-space:pre-wrap;word-break:break-word;');
    b.textContent = t;
    wrap.appendChild(b);
    list.appendChild(wrap);
    try { ctx.shapeQuery('chat_messages', 'scrollToBottom'); } catch (e2) {}
    const sc = document.getElementById('messages-scroll');
    if (sc) sc.scrollTop = sc.scrollHeight;
    return true;
  } catch (e) { return false; }
}
)(ctx); }
// <<< appendUserMessage

// >>> clearConversation
function clearConversation(ctx) { return (
(ctx) => {
  if (ctx.state && typeof ctx.state._clearAll === 'function') { ctx.state._clearAll(); return true; }
  try {
    (ctx.state && ctx.state._typingTimers ? ctx.state._typingTimers : []).forEach((id) => { try { clearTimeout(id); } catch (e) {} });
    if (ctx.state) ctx.state._typingTimers = [];
    const list = document.getElementById('messages-list');
    if (list) list.innerHTML = '';
    try { ctx.shapeQuery('chat_messages', 'showEmptyState'); } catch (e) {}
    const es = document.getElementById('messages-empty-state');
    if (es) es.style.display = '';
    const sc = document.getElementById('messages-scroll');
    if (sc) sc.scrollTop = 0;
    return true;
  } catch (e) { return false; }
}
)(ctx); }
// <<< clearConversation
