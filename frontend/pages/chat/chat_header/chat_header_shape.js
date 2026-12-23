// >>> draw
function draw(ctx) { return (
(ctx) => {
  const style = ctx.html('style', 'chat-header-style', {}, '.tk-chat-header{position:fixed;left:260px;top:0;width:calc(100% - 260px);height:52px;background:#ffffff;display:flex;flex-direction:row;align-items:center;justify-content:space-between;padding:0 16px 0 12px;box-sizing:border-box;border-bottom:1px solid rgba(0,0,0,0.08);z-index:20;font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;}.tk-ch-left{display:flex;align-items:center;gap:4px;min-width:0;position:relative;}.tk-ch-right{display:flex;align-items:center;gap:4px;}.tk-icon-btn{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:8px;border:0;background:transparent;color:#404040;cursor:pointer;}.tk-icon-btn:hover{background:#f1f1f1;}.tk-model-btn{display:inline-flex;align-items:center;gap:4px;border:0;background:transparent;padding:6px 8px;border-radius:8px;cursor:pointer;color:#0d0d0d;font-size:18px;font-weight:600;line-height:1;white-space:nowrap;}.tk-model-btn:hover{background:#f1f1f1;}.tk-share-btn{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px;border-radius:999px;border:1px solid rgba(0,0,0,0.12);background:#fff;color:#0d0d0d;font-size:13px;font-weight:500;cursor:pointer;}.tk-share-btn:hover{background:#f5f5f5;}.tk-model-drop{position:absolute;top:40px;left:36px;min-width:220px;background:#fff;border:1px solid rgba(0,0,0,0.1);border-radius:12px;box-shadow:0 8px 28px rgba(0,0,0,0.12);padding:6px;z-index:30;}.tk-model-drop.hidden{display:none;}.tk-model-opt{display:flex;align-items:center;justify-content:space-between;width:100%;text-align:left;border:0;background:transparent;padding:10px 10px;border-radius:8px;font-size:14px;color:#0d0d0d;cursor:pointer;}.tk-model-opt:hover{background:#f5f5f5;}.tk-model-opt small{color:#6e6e6e;font-size:12px;}@media (max-width:768px){.tk-chat-header{left:0;width:100%;padding:0 8px 0 8px;}.tk-share-label{display:none;}.tk-share-btn{border-color:transparent;padding:0 8px;}.tk-model-btn{font-size:17px;}}');
  const root = ctx.html('header', 'chat-header', { class: 'tk-chat-header' }, '');
  const left = ctx.html('div', 'chat-header-left', { class: 'tk-ch-left' }, '');
  const right = ctx.html('div', 'chat-header-right', { class: 'tk-ch-right' }, '');
  const toggle = ctx.html('button', 'header-sidebar-toggle', { class: 'tk-icon-btn', type: 'button', title: 'Toggle sidebar', 'aria-label': 'Toggle sidebar' }, '');
  const modelBtn = ctx.html('button', 'header-model-selector', { class: 'tk-model-btn', type: 'button', 'aria-haspopup': 'listbox', 'aria-expanded': 'false' }, '');
  const modelLabel = ctx.html('span', 'header-model-label', {}, 'ChatGPT');
  const drop = ctx.html('div', 'header-model-dropdown', { class: 'tk-model-drop hidden', role: 'listbox', 'aria-hidden': 'true' }, '');
  const opt1 = ctx.html('button', 'header-model-opt-default', { class: 'tk-model-opt', type: 'button', role: 'option', 'data-model': 'default' }, '');
  const opt1t = ctx.html('span', 'header-model-opt-default-t', {}, 'ChatGPT');
  const opt2 = ctx.html('button', 'header-model-opt-mini', { class: 'tk-model-opt', type: 'button', role: 'option', 'data-model': 'mini' }, '');
  const opt2t = ctx.html('span', 'header-model-opt-mini-t', {}, 'ChatGPT Mini');
  const share = ctx.html('button', 'header-share-button', { class: 'tk-share-btn', type: 'button', title: 'Share' }, '');
  const shareLabel = ctx.html('span', 'header-share-label', { class: 'tk-share-label' }, 'Share');
  const more = ctx.html('button', 'header-overflow-button', { class: 'tk-icon-btn', type: 'button', title: 'More options', 'aria-label': 'More options' }, '');
  const svgSide = ctx.svg('header-sidebar-icon', '<svg width="20" height="20" viewBox="0 0 20 20" fill="none" aria-hidden="true"><rect x="2" y="3" width="16" height="14" rx="2" stroke="currentColor" stroke-width="1.5"/><line x1="7.5" y1="3" x2="7.5" y2="17" stroke="currentColor" stroke-width="1.5"/></svg>', {});
  const svgChev = ctx.svg('header-chevron-icon', '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M4 6l4 4 4-4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>', {});
  const svgShare = ctx.svg('header-share-icon', '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M8 10V2M8 2L5 5M8 2l3 3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M3 9v4a1 1 0 001 1h8a1 1 0 001-1V9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>', {});
  const svgMore = ctx.svg('header-overflow-icon', '<svg width="18" height="18" viewBox="0 0 18 18" fill="currentColor" aria-hidden="true"><circle cx="4" cy="9" r="1.4"/><circle cx="9" cy="9" r="1.4"/><circle cx="14" cy="9" r="1.4"/></svg>', {});
  toggle.appendChild(svgSide);
  modelBtn.appendChild(modelLabel);
  modelBtn.appendChild(svgChev);
  opt1.appendChild(opt1t);
  opt2.appendChild(opt2t);
  drop.appendChild(opt1);
  drop.appendChild(opt2);
  share.appendChild(svgShare);
  share.appendChild(shareLabel);
  more.appendChild(svgMore);
  left.appendChild(toggle);
  left.appendChild(modelBtn);
  left.appendChild(drop);
  right.appendChild(share);
  right.appendChild(more);
  root.appendChild(left);
  root.appendChild(right);
  ctx.expose('setModelLabel', (t) => { modelLabel.textContent = t; opt1t.textContent = t; }, 'update model label text');
  ctx.expose('setDropdownOpen', (open) => { drop.classList.toggle('hidden', !open); modelBtn.setAttribute('aria-expanded', String(!!open)); drop.setAttribute('aria-hidden', String(!open)); }, 'show or hide model dropdown');
  ctx.render('app-root');
}
)(ctx); }
// <<< draw
