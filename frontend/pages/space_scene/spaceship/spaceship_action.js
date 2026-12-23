// >>> initSpaceshipFlight
function initSpaceshipFlight(ctx) { return (
(ctx) => {
  // SINGLE TRANSFORM OWNER: placement-positioned wrapper only.
  // The floor-plan wrapper (left:50% top:58% 160x160) is exposed via getShipRoot
  // as the outermost element. We animate ONLY that element with
  // translateX(-50%) translateY(offsetPx). Inner #spaceship / #spaceship-art /
  // #cockpit are NEVER transformed here (no double-centering).
  // ANCHORED TO FIRST FRAME: start=null then first rAF timestamp; never performance.now()%14000.
  if (ctx.__shipRaf) { cancelAnimationFrame(ctx.__shipRaf); ctx.__shipRaf = 0; }
  let root = null;
  let art = null;
  try { root = ctx.shapeQuery('spaceship', 'getShipRoot'); } catch (e) { root = null; }
  try { art = ctx.shapeQuery('spaceship', 'getShipArt'); } catch (e) { art = null; }
  const el = root || art;
  if (!el) return;
  // Ensure visible: never opacity:0 / scale(0) initial state.
  el.style.opacity = '1';
  el.style.visibility = 'visible';
  // Thruster flame element: flicker ONLY the flame inside #thruster, never whole ship.
  let flame = null;
  try {
    const scope = art || el;
    flame = scope.querySelector('#thruster .flame, #thruster-flame, #thruster .thruster-flame, #flame');
    if (!flame) {
      const thr = scope.querySelector('#thruster');
      if (thr) flame = thr.querySelector('path, polygon, ellipse, g');
    }
  } catch (e) { flame = null; }
  if (flame) {
    flame.style.opacity = '1';
    flame.style.transformOrigin = '50% 0%';
    flame.style.transformBox = 'fill-box';
  }
  const DURATION = 14000;
  let start = null;
  const vh = () => (typeof window !== 'undefined' && window.innerHeight ? window.innerHeight : 800);
  function loop(now) {
    if (start === null || start === undefined) start = now;
    const elapsed = (now - start) % DURATION;
    const progress = elapsed / DURATION;
    const offset = -progress * vh() * 0.55;
    el.style.transform = 'translateX(-50%) translateY(' + offset + 'px)';
    if (flame) {
      const t = now / 90;
      const s = 0.85 + 0.15 * Math.abs(Math.sin(t)) + 0.05 * Math.sin(t * 2.7);
      flame.style.transform = 'scaleY(' + s.toFixed(3) + ') scaleX(' + (1 + 0.06 * Math.sin(t * 1.3)).toFixed(3) + ')';
      flame.style.opacity = (0.75 + 0.25 * Math.abs(Math.sin(t * 1.7))).toFixed(3);
    }
    ctx.__shipRaf = requestAnimationFrame(loop);
  }
  ctx.__shipStart = null;
  // t=0 -> offset=0 so ship sits at top58% centered and visible on first frame.
  ctx.__shipRaf = requestAnimationFrame(loop);
}
)(ctx); }
// <<< initSpaceshipFlight

// >>> stopSpaceshipFlight
function stopSpaceshipFlight(ctx) { return (
(ctx) => {
  if (ctx.__shipRaf) { cancelAnimationFrame(ctx.__shipRaf); ctx.__shipRaf = 0; }
  ctx.__shipStart = null;
}
)(ctx); }
// <<< stopSpaceshipFlight
