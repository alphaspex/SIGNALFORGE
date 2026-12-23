// >>> wireGoblins
function wireGoblins(ctx) { return (
(ctx) => {
  ctx.declareSignal('GOBLINS_MOVE', { goblinIds: 'array', offset: 'number' }, 'goblins moved identically');
  const goblinIds = ['goblin-1', 'goblin-2'];
  const DURATION_MS = 14000;
  const TRAVEL_VH = 0.55;
  let start = null;
  let rafId = null;
  function tick(now) {
    if (start === null) { start = now; }
    const elapsed = (now - start) % DURATION_MS;
    const progress = elapsed / DURATION_MS;
    const vh = (typeof window !== 'undefined' && window.innerHeight) ? window.innerHeight : 800;
    const offset = -progress * vh * TRAVEL_VH;
    const wrap = document.getElementById('goblins-wrap');
    if (wrap) {
      wrap.style.transform = `translateX(-50%) translateY(${offset}px)`;
    }
    ctx.emit('GOBLINS_MOVE', { goblinIds, offset });
    rafId = requestAnimationFrame(tick);
  }
  function ensureRunning() {
    if (rafId === null) {
      rafId = requestAnimationFrame(tick);
    }
  }
  ctx.on('click', 'goblin-1', () => { ensureRunning(); });
  ctx.on('click', 'goblin-2', () => { ensureRunning(); });
  ensureRunning();
}
)(ctx); }
// <<< wireGoblins

// >>> cleanup
function cleanup(ctx) { return (
function cleanup(ctx) { return (
(ctx) => {
  // No persistent resources to clean up; requestAnimationFrame is managed internally.
}
)(ctx); }
)(ctx); }
// <<< cleanup
