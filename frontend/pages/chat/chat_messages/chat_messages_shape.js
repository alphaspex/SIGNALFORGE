// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('section', 'chat-messages', { role: 'region', 'aria-label': 'Chat messages', style: 'position:absolute;left:260px;top:52px;width:calc(100% - 260px);height:calc(100% - 180px);background:#ffffff;overflow:hidden;box-sizing:border-box;display:block;' });
  const scroll = ctx.html('div', 'messages-scroll', { role: 'log', 'aria-live': 'polite', 'aria-label': 'Conversation', tabindex: '0', style: 'width:100%;height:100%;overflow-y:auto;overflow-x:hidden;box-sizing:border-box;background:#ffffff;scroll-behavior:smooth;' });
  const column = ctx.html('div', 'messages-column', { style: 'max-width:768px;margin:0 auto;padding:24px 16px 32px;box-sizing:border-box;min-height:100%;display:flex;flex-direction:column;' });
  const list = ctx.html('div', 'messages-list', { role: 'log', 'aria-live': 'polite', style: 'display:flex;flex-direction:column;gap:16px;width:100%;box-sizing:border-box;' });
  const empty = ctx.html('div', 'messages-empty-state', { style: 'flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:48px 16px 64px;box-sizing:border-box;min-height:320px;' });
  const heading = ctx.html('h1', 'messages-heading', { style: 'margin:0 0 24px 0;font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:clamp(28px,4vw,32px);font-weight:600;line-height:1.25;color:#0d0d0d;letter-spacing:-0.01em;' }, 'What can I help with?');
  const chipsRow = ctx.html('div', 'messages-chips', { style: 'display:flex;flex-wrap:wrap;gap:10px;justify-content:center;align-items:center;max-width:560px;' });
  const texts = ['Explain a concept', 'Write a message', 'Brainstorm ideas', 'Help me code'];
  const chipEls = texts.map((t) => {
    const b = ctx.html('button', '', { class: 'suggestion-chip', 'data-text': t, type: 'button', style: 'border:1px solid #d9d9e3;border-radius:9999px;background:#ffffff;color:#353740;font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:13.5px;line-height:1.4;padding:9px 16px;cursor:pointer;white-space:nowrap;box-sizing:border-box;transition:background-color 150ms ease,border-color 150ms ease;' }, t);
    b.setAttribute('class', 'suggestion-chip');
    b.setAttribute('data-text', t);
    b.addEventListener('mouseover', () => { b.style.backgroundColor = '#f2f2f2'; b.style.borderColor = '#c5c5d2'; });
    b.addEventListener('mouseout', () => { b.style.backgroundColor = '#ffffff'; b.style.borderColor = '#d9d9e3'; });
    b.addEventListener('focus', () => { b.style.backgroundColor = '#f2f2f2'; b.style.outline = '2px solid #10a37f'; b.style.outlineOffset = '2px'; });
    b.addEventListener('blur', () => { b.style.backgroundColor = '#ffffff'; b.style.outline = 'none'; });
    chipsRow.appendChild(b);
    return b;
  });
  empty.appendChild(heading);
  empty.appendChild(chipsRow);
  column.appendChild(list);
  column.appendChild(empty);
  scroll.appendChild(column);
  root.appendChild(scroll);
  const showEmpty = () => { empty.style.display = 'flex'; };
  const hideEmpty = () => { empty.style.display = 'none'; };
  const toBottom = () => { try { scroll.scrollTop = scroll.scrollHeight; } catch (e) {} };
  ctx.expose('getRoot', () => root, 'getter for #chat-messages');
  ctx.expose('getScroll', () => scroll, 'getter for #messages-scroll');
  ctx.expose('getEmptyState', () => empty, 'getter for #messages-empty-state');
  ctx.expose('getMessagesList', () => list, 'getter for #messages-list');
  ctx.expose('getChips', () => Array.from(chipsRow.querySelectorAll('.suggestion-chip')), 'getter for suggestion chips');
  ctx.expose('showEmptyState', showEmpty, 'show empty state');
  ctx.expose('hideEmptyState', hideEmpty, 'hide empty state');
  ctx.expose('scrollToBottom', toBottom, 'scroll messages-scroll to bottom');
  ctx.render('app-root');
}
)(ctx); }
// <<< draw
