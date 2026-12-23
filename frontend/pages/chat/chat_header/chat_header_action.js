// >>> wireHeader
function wireHeader(ctx) { return (
(ctx) => {
  ctx.declareSignal('CHAT_TOGGLE_SIDEBAR', {}, 'request sidebar toggle');
  let dropdownOpen = false;
  let overflowOpen = false;
  const setOpen = (open) => {
    dropdownOpen = open;
    ctx.shapeQuery('chat_header', 'setDropdownOpen', { open });
  };
  ctx.on('click', 'header-sidebar-toggle', () => {
    ctx.emit('CHAT_TOGGLE_SIDEBAR', {});
  });
  ctx.on('click', 'header-model-selector', () => {
    setOpen(!dropdownOpen);
  });
  ctx.on('click', 'header-model-dropdown', (e) => {
    const raw = e && e.target;
    const opt = raw && raw.closest ? raw.closest('[data-model-option]') : null;
    const node = opt || raw;
    const label = node && node.dataset && node.dataset.modelOption ? node.dataset.modelOption : (node && node.textContent ? node.textContent.trim() : '');
    if (label === 'ChatGPT' || label === 'ChatGPT Mini') {
      ctx.shapeQuery('chat_header', 'setModelLabel', { label });
      setOpen(false);
    }
  });
  ctx.on('click', 'document', (e) => {
    if (!dropdownOpen) return;
    const t = e && e.target;
    if (t && t.closest) {
      if (t.closest('#header-model-selector') || t.closest('#header-model-dropdown')) return;
    }
    setOpen(false);
  });
  ctx.on('click', 'header-share-button', () => {
    try {
      const url = window.location ? window.location.href : '';
      if (url && navigator && navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).catch(() => {});
      }
    } catch (_) {}
  });
  ctx.on('click', 'header-overflow-button', () => {
    overflowOpen = !overflowOpen;
  });
}
)(ctx); }
// <<< wireHeader
