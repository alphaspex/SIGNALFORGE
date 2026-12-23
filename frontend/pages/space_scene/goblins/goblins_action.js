// >>> wireGoblins
function wireGoblins(ctx) { return (
function wireGoblins(ctx) { return (
(ctx) => {
  const goblinIds = ['goblin-1', 'goblin-2'];
  const speed = 1;
  let rafId = null;
  let startTime = null;

  function animate(timestamp) {
    if (!startTime) startTime = timestamp;
    const elapsed = timestamp - startTime;
    const offset = elapsed * speed;

    goblinIds.forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        el.style.transform = `translateY(-${offset}px)`;
      }
    });

    ctx.emit('GOBLINS_MOVE', { goblinIds, offset });
    rafId = requestAnimationFrame(animate);
  }

  ctx.declareSignal('GOBLINS_MOVE', {
    goblinIds: 'array',
    offset: 'number'
  }, 'goblins moved identically');

  ctx.on('click', 'goblin-1', () => {
    startTime = null;
    rafId = requestAnimationFrame(animate);
  });

  ctx.on('click', 'goblin-2', () => {
    startTime = null;
    rafId = requestAnimationFrame(animate);
  });

  rafId = requestAnimationFrame(animate);
}
)(ctx); }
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
