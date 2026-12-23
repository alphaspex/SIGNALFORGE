// >>> wireComposer
function wireComposer(ctx) { return (
(ctx) => {
  ctx.declareSignal('CHAT_MESSAGE_SENT', { text: 'string' }, 'trimmed composer text sent');
  const form = ctx.shapeQuery('chat_composer', 'getForm');
  const input = ctx.shapeQuery('chat_composer', 'getInput');
  const send = ctx.shapeQuery('chat_composer', 'getSend');
  if (!form || !input || !send) return;
  const MAX_H = 160;
  const autoResize = () => {
    input.style.height = 'auto';
    const h = input.scrollHeight;
    if (h > MAX_H) {
      input.style.height = MAX_H + 'px';
      input.style.overflowY = 'auto';
    } else {
      input.style.height = h + 'px';
      input.style.overflowY = 'hidden';
    }
  };
  const updateSend = () => {
    const empty = input.value.trim().length === 0;
    send.disabled = empty;
  };
  const resetComposer = (doFocus) => {
    input.value = '';
    input.style.height = 'auto';
    input.style.overflowY = 'hidden';
    autoResize();
    updateSend();
    send.disabled = true;
    if (doFocus) { try { input.focus(); } catch (_) {} }
  };
  const doSend = async () => {
    const text = input.value.trim();
    if (!text) return;
    await ctx.emit('CHAT_MESSAGE_SENT', { text });
    input.value = '';
    input.style.height = 'auto';
    input.style.overflowY = 'hidden';
    autoResize();
    send.disabled = true;
    try { input.focus(); } catch (_) {}
  };
  ctx.on('input', 'composer-input', () => { autoResize(); updateSend(); });
  ctx.on('keydown', 'composer-input', (e) => {
    if (e && e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      doSend();
    }
  });
  ctx.on('click', 'composer-send', () => { if (!send.disabled) doSend(); });
  ctx.on('submit', 'composer-form', (e) => { if (e) e.preventDefault(); doSend(); });
  ctx.onSignal('CHAT_NEW_CHAT', () => { resetComposer(true); });
  ctx.onSignal('CHAT_SELECT_CHAT', () => { try { input.focus(); } catch (_) {} });
  send.disabled = true;
  input.style.height = 'auto';
  input.style.overflowY = 'hidden';
  autoResize();
  updateSend();
  send.disabled = true;
}
)(ctx); }
// <<< wireComposer
