// >>> initSidebar
function initSidebar(ctx) { return (
(ctx) => {
  ctx.declareSignal('CHAT_NEW_CHAT', {}, 'request new chat and clear selection');
  ctx.declareSignal('CHAT_SELECT_CHAT', { title: 'string' }, 'history item selected with title');
  ctx.declareSignal('CHAT_TOGGLE_SIDEBAR', {}, 'toggle collapsed/open sidebar state');
  ctx.declareSignal('CHAT_MESSAGE_SENT', { text: 'string' }, 'observed message sent for history title update');

  const BREAKPOINT = 768;
  const isMobile = () => window.innerWidth < BREAKPOINT;

  const getSidebarEl = () => document.getElementById('chat-sidebar');

  const applyToggleState = () => {
    const el = getSidebarEl();
    if (!el) return;
    if (isMobile()) {
      const isOpen = el.classList.contains('open');
      if (isOpen) {
        el.classList.remove('open');
      } else {
        el.classList.add('open');
      }
      try { ctx.shapeQuery('chat_sidebar', 'setCollapsed', false); } catch (e) {}
    } else {
      const isCollapsed = el.classList.contains('collapsed');
      try { ctx.shapeQuery('chat_sidebar', 'setCollapsed', !isCollapsed); } catch (e) {
        el.classList.toggle('collapsed');
      }
      el.classList.remove('open');
    }
  };

  const ensureInitialVisibility = () => {
    const el = getSidebarEl();
    if (!el) return;
    if (!isMobile()) {
      el.classList.remove('open');
      try { ctx.shapeQuery('chat_sidebar', 'setCollapsed', false); } catch (e) {
        el.classList.remove('collapsed');
      }
    } else {
      el.classList.remove('open');
      try { ctx.shapeQuery('chat_sidebar', 'setCollapsed', true); } catch (e) {}
    }
  };

  const getTitleFromItem = (item) => {
    if (!item) return '';
    const ds = item.dataset && item.dataset.title;
    if (ds && String(ds).trim()) return String(ds).trim();
    const t = (item.textContent || '').trim().replace(/\s+/g, ' ');
    return t.slice(0, 80);
  };

  const onHistoryClick = (e) => {
    const container = e.currentTarget || document.getElementById('sidebar-history');
    const target = e.target && e.target.closest ? e.target.closest('.sidebar-history-item') : null;
    if (!target || (container && !container.contains(target))) return;
    const title = getTitleFromItem(target);
    try { ctx.shapeQuery('chat_sidebar', 'setSelectedHistoryItem', target); } catch (err) {}
    ctx.emit('CHAT_SELECT_CHAT', { title });
    if (isMobile()) {
      const el = getSidebarEl();
      if (el) el.classList.remove('open');
    }
  };

  const onNewChatClick = () => {
    try { ctx.shapeQuery('chat_sidebar', 'clearSelectedHistory'); } catch (e) {}
    ctx.emit('CHAT_NEW_CHAT', {});
    if (isMobile()) {
      const el = getSidebarEl();
      if (el) el.classList.remove('open');
    }
  };

  const onSidebarClickForToggle = (e) => {
    const btn = e.target && e.target.closest ? e.target.closest('[data-action="toggle"]') : null;
    if (!btn) return;
    e.preventDefault && e.preventDefault();
    applyToggleState();
    ctx.emit('CHAT_TOGGLE_SIDEBAR', {});
  };

  const onDocumentToggleClick = (e) => {
    const btn = e.target && e.target.closest ? e.target.closest('[data-action="toggle"]') : null;
    if (!btn) return;
    const sidebar = getSidebarEl();
    if (sidebar && sidebar.contains(btn)) return;
    applyToggleState();
    ctx.emit('CHAT_TOGGLE_SIDEBAR', {});
  };

  ctx.on('click', 'sidebar-history', onHistoryClick);
  ctx.on('click', 'sidebar-new-chat', onNewChatClick);
  ctx.on('click', 'chat-sidebar', onSidebarClickForToggle);
  document.addEventListener('click', onDocumentToggleClick);

  ctx.listen('CHAT_TOGGLE_SIDEBAR', () => {
    applyToggleState();
  });

  ctx.listen('CHAT_MESSAGE_SENT', (payload) => {
    try {
      const p = payload || {};
      const raw = p.text ?? p.message ?? p.content ?? '';
      const text = String(raw || '').trim();
      if (!text) return;
      const title = text.replace(/\s+/g, ' ').slice(0, 60);
      let items = [];
      try { items = ctx.shapeQuery('chat_sidebar', 'getHistoryItems') || []; } catch (e) { items = []; }
      const arr = Array.from(items || []);
      const exists = arr.some((it) => getTitleFromItem(it) === title);
      if (exists) {
        const found = arr.find((it) => getTitleFromItem(it) === title);
        if (found) { try { ctx.shapeQuery('chat_sidebar', 'setSelectedHistoryItem', found); } catch (e) {} }
        return;
      }
      try { ctx.shapeQuery('chat_sidebar', 'prependHistoryItem', title); } catch (e) {}
    } catch (e) {}
  });

  ensureInitialVisibility();
}
)(ctx); }
// <<< initSidebar
