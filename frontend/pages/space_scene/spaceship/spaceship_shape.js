// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'spaceship', { style: 'position:absolute;left:50%;top:58%;width:160px;height:160px;transform:translateX(-50%);pointer-events:none;z-index:5;', role: 'img', 'aria-label': 'Premium spaceship ascending' });
  const styleEl = ctx.html('style', 'spaceship-style', {}, '@keyframes ship-flame-flicker{0%,100%{transform:scaleY(1) scaleX(1);opacity:1}30%{transform:scaleY(1.12) scaleX(0.94);opacity:0.95}60%{transform:scaleY(0.84) scaleX(1.07);opacity:0.85}}');
  const art = ctx.svg('svg', 'spaceship-art', { viewBox: '0 0 160 160', width: '160', height: '160', style: 'width:100%;height:100%;display:block;overflow:visible;', 'aria-hidden': 'true' });
  const defs = ctx.svg('defs', 'spaceship-defs', {});
  const hullGrad = ctx.svg('linearGradient', 'spaceship-hullgrad', { id: 'shipHullGrad', x1: '0', y1: '0', x2: '1', y2: '0' });
  const hs1 = ctx.svg('stop', 'spaceship-hs1', { offset: '0%', 'stop-color': '#8e9bb0' });
  const hs2 = ctx.svg('stop', 'spaceship-hs2', { offset: '35%', 'stop-color': '#e8eef6' });
  const hs3 = ctx.svg('stop', 'spaceship-hs3', { offset: '65%', 'stop-color': '#b9c6da' });
  const hs4 = ctx.svg('stop', 'spaceship-hs4', { offset: '100%', 'stop-color': '#5d6b84' });
  const glassGrad = ctx.svg('linearGradient', 'spaceship-glassgrad', { id: 'shipGlassGrad', x1: '0', y1: '0', x2: '0', y2: '1' });
  const gs1 = ctx.svg('stop', 'spaceship-gs1', { offset: '0%', 'stop-color': '#d8f4ff' });
  const gs2 = ctx.svg('stop', 'spaceship-gs2', { offset: '45%', 'stop-color': '#4aa8e8' });
  const gs3 = ctx.svg('stop', 'spaceship-gs3', { offset: '100%', 'stop-color': '#0e2f5a' });
  const flameGrad = ctx.svg('linearGradient', 'spaceship-flamegrad', { id: 'shipFlameGrad', x1: '0', y1: '0', x2: '0', y2: '1' });
  const fs1 = ctx.svg('stop', 'spaceship-fs1', { offset: '0%', 'stop-color': '#fff7c2' });
  const fs2 = ctx.svg('stop', 'spaceship-fs2', { offset: '45%', 'stop-color': '#ffb03a' });
  const fs3 = ctx.svg('stop', 'spaceship-fs3', { offset: '100%', 'stop-color': '#ff5a2a' });
  const finGrad = ctx.svg('linearGradient', 'spaceship-fingrad', { id: 'shipFinGrad', x1: '0', y1: '0', x2: '0', y2: '1' });
  const fns1 = ctx.svg('stop', 'spaceship-fns1', { offset: '0%', 'stop-color': '#d64545' });
  const fns2 = ctx.svg('stop', 'spaceship-fns2', { offset: '100%', 'stop-color': '#7a1f2b' });
  const finL = ctx.svg('path', 'spaceship-finL', { d: 'M48 88 L22 128 L46 124 L56 104 Z', fill: 'url(#shipFinGrad)', stroke: '#3a1420', 'stroke-width': '2', 'stroke-linejoin': 'round' });
  const finR = ctx.svg('path', 'spaceship-finR', { d: 'M112 88 L138 128 L114 124 L104 104 Z', fill: 'url(#shipFinGrad)', stroke: '#3a1420', 'stroke-width': '2', 'stroke-linejoin': 'round' });
  const finLHi = ctx.svg('path', 'spaceship-finLhi', { d: 'M42 96 L28 120 L38 118 Z', fill: '#ff8a8a', opacity: '0.7' });
  const finRHi = ctx.svg('path', 'spaceship-finRhi', { d: 'M118 96 L132 120 L122 118 Z', fill: '#ff8a8a', opacity: '0.7' });
  const hull = ctx.svg('path', 'spaceship-hull', { d: 'M80 8 C96 28 104 58 104 92 L104 108 C104 114 99 118 80 118 C61 118 56 114 56 108 L56 92 C56 58 64 28 80 8 Z', fill: 'url(#shipHullGrad)', stroke: '#2b3446', 'stroke-width': '2.5', 'stroke-linejoin': 'round' });
  const nose = ctx.svg('path', 'spaceship-nose', { d: 'M80 8 C88 18 94 28 97 40 L63 40 C66 28 72 18 80 8 Z', fill: '#c8323c', stroke: '#2b3446', 'stroke-width': '2', 'stroke-linejoin': 'round' });
  const bellyShade = ctx.svg('path', 'spaceship-shade', { d: 'M88 44 C94 60 96 80 95 106 C93 112 90 115 84 116 C92 90 91 64 84 42 Z', fill: '#ffffff', opacity: '0.35' });
  const panel1 = ctx.svg('rect', 'spaceship-panel1', { x: '62', y: '92', width: '36', height: '6', rx: '3', fill: '#2b3446', opacity: '0.85' });
  const panel2 = ctx.svg('rect', 'spaceship-panel2', { x: '64', y: '102', width: '32', height: '4', rx: '2', fill: '#2b3446', opacity: '0.55' });
  const winL = ctx.svg('circle', 'spaceship-winL', { cx: '68', cy: '72', r: '4.5', fill: '#0e2f5a', stroke: '#e8eef6', 'stroke-width': '1.5' });
  const winR = ctx.svg('circle', 'spaceship-winR', { cx: '92', cy: '72', r: '4.5', fill: '#0e2f5a', stroke: '#e8eef6', 'stroke-width': '1.5' });
  const riv1 = ctx.svg('circle', 'spaceship-riv1', { cx: '62', cy: '52', r: '1.6', fill: '#2b3446', opacity: '0.7' });
  const riv2 = ctx.svg('circle', 'spaceship-riv2', { cx: '98', cy: '52', r: '1.6', fill: '#2b3446', opacity: '0.7' });
  const riv3 = ctx.svg('circle', 'spaceship-riv3', { cx: '62', cy: '84', r: '1.6', fill: '#2b3446', opacity: '0.7' });
  const riv4 = ctx.svg('circle', 'spaceship-riv4', { cx: '98', cy: '84', r: '1.6', fill: '#2b3446', opacity: '0.7' });
  const cockpit = ctx.svg('ellipse', 'cockpit', { cx: '80', cy: '60', rx: '13', ry: '16', fill: 'url(#shipGlassGrad)', stroke: '#1a2333', 'stroke-width': '2.5' });
  const cockpitHi = ctx.svg('ellipse', 'spaceship-cockpithi', { cx: '75.5', cy: '53', rx: '4.5', ry: '7', fill: '#ffffff', opacity: '0.85', transform: 'rotate(-18 75.5 53)' });
  const cockpitDot = ctx.svg('circle', 'spaceship-cockpitdot', { cx: '84', cy: '66', r: '2', fill: '#bfe9ff', opacity: '0.9' });
  const engine = ctx.svg('rect', 'spaceship-engine', { x: '62', y: '116', width: '36', height: '10', rx: '3', fill: '#2b3446' });
  const thruster = ctx.svg('path', 'thruster', { d: 'M68 126 L92 126 L86 152 L80 158 L74 152 Z', fill: 'url(#shipFlameGrad)', stroke: '#7a1f00', 'stroke-width': '1.5', 'stroke-linejoin': 'round', style: 'transform-origin:80px 126px;transform-box:fill-box;animation:ship-flame-flicker 0.28s ease-in-out infinite;' });
  const flameCore = ctx.svg('path', 'spaceship-flamecore', { d: 'M74 127 L86 127 L82 145 L80 148 L78 145 Z', fill: '#fffbe0', opacity: '0.95', style: 'transform-origin:80px 126px;transform-box:fill-box;animation:ship-flame-flicker 0.28s ease-in-out infinite;' });
  const tick = () => { const progress = ((performance.now() % 14000) / 14000); root.style.transform = `translateX(-50%) translateY(${-progress * window.innerHeight * 0.55}px)`; requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
  ctx.render('space_scene');
}
)(ctx); }
// <<< draw
