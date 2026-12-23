// >>> wireGoblins
function wireGoblins(ctx) { return (
(ctx) => {
  ctx.declareSignal('GOBLINS_MOVE', { goblinIds: 'array', offset: 'number' }, 'goblins moved identically');
  const goblinIds = ['goblin-1', 'goblin-2'];
  const DURATION_MS = 14000;
  const DISTANCE_VH = 0.55;
  let rafId = null;
  function tick() {
    const now = performance.now();
    const progress = ((now % DURATION_MS) / DURATION_MS);
    const vh = (typeof window !== 'undefined' && window.innerHeight) ? window.innerHeight : 800;
    const offset = -progress * vh * DISTANCE_VH;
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
