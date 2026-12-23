// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'chat-composer', { style: 'width:100%;height:100%;min-height:128px;max-height:128px;background:#ffffff;display:flex;justify-content:center;align-items:flex-start;box-sizing:border-box;overflow:hidden;' });
  const inner = ctx.html('div', 'composer-inner', { style: 'width:100%;max-width:768px;padding:8px 16px 6px 16px;box-sizing:border-box;display:flex;flex-direction:column;gap:6px;' });
  root.appendChild(inner);
  const form = ctx.html('form', 'composer-form', { style: 'width:100%;margin:0;padding:0;' });
  inner.appendChild(form);
  const pill = ctx.html('div', 'composer-pill', { style: 'display:flex;flex-direction:row;align-items:flex-end;gap:6px;padding:8px;border:1px solid #e5e5e5;border-radius:28px;background:#ffffff;box-shadow:0 1px 4px rgba(0,0,0,0.06),0 4px 12px rgba(0,0,0,0.04);box-sizing:border-box;width:100%;' });
  form.appendChild(pill);
  const plusBtn = ctx.html('button', 'composer-plus', { type: 'button', tabindex: '0', title: 'Add', 'aria-label': 'Add attachment', style: 'flex:0 0 auto;width:36px;height:36px;border-radius:50%;border:1px solid #e5e5e5;background:#ffffff;color:#111827;display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0;' });
  plusBtn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  pill.appendChild(plusBtn);
  const input = ctx.html('textarea', 'composer-input', { rows: '1', placeholder: 'Ask anything', 'aria-label': 'Ask anything', style: 'flex:1 1 auto;min-width:0;border:none;outline:none;resize:none;background:transparent;font-size:16px;line-height:24px;font-family:inherit;color:#111827;padding:6px 4px;max-height:72px;overflow-y:auto;display:block;' });
  pill.appendChild(input);
  const micBtn = ctx.html('button', 'composer-mic', { type: 'button', tabindex: '0', title: 'Voice input', 'aria-label': 'Voice input', style: 'flex:0 0 auto;width:36px;height:36px;border-radius:50%;border:none;background:transparent;color:#374151;display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0;' });
  micBtn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3" stroke="currentColor" stroke-width="1.8"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
  pill.appendChild(micBtn);
  const sendBtn = ctx.html('button', 'composer-send', { type: 'submit', disabled: '', title: 'Send', 'aria-label': 'Send message', style: 'flex:0 0 auto;width:36px;height:36px;border-radius:50%;border:none;background:#000000;color:#ffffff;display:flex;align-items:center;justify-content:center;cursor:pointer;padding:0;opacity:0.35;' });
  sendBtn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  sendBtn.disabled = true;
  pill.appendChild(sendBtn);
  const note = ctx.html('p', 'composer-disclaimer', { style: 'margin:0;padding:0;text-align:center;font-size:12px;line-height:16px;color:#6b7280;font-family:inherit;' }, 'ChatGPT can make mistakes. Check important info.');
  inner.appendChild(note);
  ctx.expose('getInput', () => { return input; }, 'return composer-input textarea element');
  ctx.expose('getSend', () => { return sendBtn; }, 'return composer-send button element');
  ctx.expose('getForm', () => { return form; }, 'return composer-form element');
  ctx.render('app-root');
}
)(ctx); }
// <<< draw
