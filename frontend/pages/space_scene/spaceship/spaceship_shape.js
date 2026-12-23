// >>> draw
function draw(ctx) { return (
(ctx) => {
  const root = ctx.html('div', 'spaceship', { style: 'position:relative;width:100%;height:100%;pointer-events:none;z-index:5;opacity:1;visibility:visible;display:block;filter:drop-shadow(0 0 12px rgba(80,200,255,.8));', role: 'img', 'aria-label': 'Premium spaceship' });
  const styleEl = ctx.html('style', 'spaceship-style', {}, '@keyframes ship-flame-flicker{0%,100%{transform:scaleY(1) scaleX(1);opacity:1}30%{transform:scaleY(1.14) scaleX(0.92);opacity:.95}60%{transform:scaleY(0.82) scaleX(1.08);opacity:.85}}');
  const art = ctx.svg('svg', 'spaceship-art', { viewBox: '0 0 160 160', width: '160', height: '160', preserveAspectRatio: 'xMidYMid meet', style: 'display:block;width:100%;height:100%;opacity:1;visibility:visible;position:relative;z-index:20;overflow:visible;filter:drop-shadow(0 0 12px rgba(80,200,255,.8));' });
  const defs = ctx.svg('defs', 'spaceship-defs', {});
  const hullGrad = ctx.svg('linearGradient', 'spaceship-hullgrad', { id: 'shipHullGrad', x1: '0', y1: '0', x2: '1', y2: '0' });
  const hs1 = ctx.svg('stop', 'spaceship-hs1', { offset: '0%', 'stop-color': '#7d8ca6' });
  const hs2 = ctx.svg('stop', 'spaceship-hs2', { offset: '32%', 'stop-color': '#f2f7ff' });
  const hs3 = ctx.svg('stop', 'spaceship-hs3', { offset: '58%', 'stop-color': '#9fe8ff' });
  const hs4 = ctx.svg('stop', 'spaceship-hs4', { offset: '100%', 'stop-color': '#4a5a78' });
  const glassGrad = ctx.svg('linearGradient', 'spaceship-glassgrad', { id: 'shipGlassGrad', x1: '0', y1: '0', x2: '0', y2: '1' });
  const gs1 = ctx.svg('stop', 'spaceship-gs1', { offset: '0%', 'stop-color': '#e6fbff' });
  const gs2 = ctx.svg('stop', 'spaceship-gs2', { offset: '45%', 'stop-color': '#4fc3ff' });
  const gs3 = ctx.svg('stop', 'spaceship-gs3', { offset: '100%', 'stop-color': '#0b2c5e' });
  const flameGrad = ctx.svg('linearGradient', 'spaceship-flamegrad', { id: 'shipFlameGrad', x1: '0', y1: '0', x2: '0', y2: '1' });
  const fs1 = ctx.svg('stop', 'spaceship-fs1', { offset: '0%', 'stop-color': '#fffcc8' });
  const fs2 = ctx.svg('stop', 'spaceship-fs2', { offset: '45%', 'stop-color': '#ffb03a' });
  const fs3 = ctx.svg('stop', 'spaceship-fs3', { offset: '100%', 'stop-color': '#ff4d1e' });
  const finGrad = ctx.svg('linearGradient', 'spaceship-fingrad', { id: 'shipFinGrad', x1: '0', y1: '0', x2: '0', y2: '1' });
  const fns1 = ctx.svg('stop', 'spaceship-fns1', { offset: '0%', 'stop-color': '#ff6b6b' });
  const fns2 = ctx.svg('stop', 'spaceship-fns2', { offset: '100%', 'stop-color': '#7a1f2b' });
  const finL = ctx.svg('path', 'spaceship-finL', { d: 'M48 88 L22 128 L46 124 L56 104 Z', fill: 'url(#shipFinGrad)', stroke: '#2a0f16', 'stroke-width': '2', 'stroke-linejoin': 'round', opacity: '1' });
  const finR = ctx.svg('path', 'spaceship-finR', { d: 'M112 88 L138 128 L114 124 L104 104 Z', fill: 'url(#shipFinGrad)', stroke: '#2a0f16', 'stroke-width': '2', 'stroke-linejoin': 'round', opacity: '1' });
  const finLHi = ctx.svg('path', 'spaceship-finLhi', { d: 'M42 96 L28 120 L38 118 Z', fill: '#ffb3b3', opacity: '0.85' });
  const finRHi = ctx.svg('path', 'spaceship-finRhi', { d: 'M118 96 L132 120 L122 118 Z', fill: '#ffb3b3', opacity: '0.85' });
  const hull = ctx.svg('path', 'spaceship-hull', { d: 'M80 8 C96 28 104 58 104 92 L104 108 C104 114 99 118 80 118 C61 118 56 114 56 108 L56 92 C56 58 64 28 80 8 Z', fill: 'url(#shipHullGrad)', stroke: '#1c2536', 'stroke-width': '2.5', 'stroke-linejoin': 'round', opacity: '1' });
  const nose = ctx.svg('path', 'spaceship-nose', { d: 'M80 8 C88 18 94 28 97 40 L63 40 C66 28 72 18 80 8 Z', fill: '#e83a46', stroke: '#1c2536', 'stroke-width': '2', 'stroke-linejoin': 'round', opacity: '1' });
  const shade = ctx.svg('path', 'spaceship-shade', { d: 'M88 44 C94 60 96 80 95 106 C93 112 90 115 84 116 C92 90 91 64 84 42 Z', fill: '#ffffff', opacity: '0.4' });
  const panel1 = ctx.svg('rect', 'spaceship-panel1', { x: '62', y: '92', width: '36', height: '6', rx: '3', fill: '#1c2536', opacity: '0.9' });
  const panel2 = ctx.svg('rect', 'spaceship-panel2', { x: '64', y: '102', width: '32', height: '4', rx: '2', fill: '#1c2536', opacity: '0.6' });
  const winL = ctx.svg('circle', 'spaceship-winL', { cx: '68', cy: '72', r: '4.5', fill: '#0e2f5a', stroke: '#ffffff', 'stroke-width': '1.5', opacity: '1' });
  const winR = ctx.svg('circle', 'spaceship-winR', { cx: '92', cy: '72', r: '4.5', fill: '#0e2f5a', stroke: '#ffffff', 'stroke-width': '1.5', opacity: '1' });
  const cockpit = ctx.svg('ellipse', 'cockpit', { cx: '80', cy: '60', rx: '13', ry: '16', fill: 'url(#shipGlassGrad)', stroke: '#101826', 'stroke-width': '2.5', opacity: '1' });
  const cockpitHi = ctx.svg('ellipse', 'spaceship-cockpithi', { cx: '75.5', cy: '53', rx: '4.5', ry: '7', fill: '#ffffff', opacity: '0.9', transform: 'rotate(-18 75.5 53)' });
  const engine = ctx.svg('rect', 'spaceship-engine', { x: '62', y: '116', width: '36', height: '10', rx: '3', fill: '#1c2536', opacity: '1' });
  const thruster = ctx.svg('path', 'thruster', { d: 'M68 126 L92 126 L86 152 L80 158 L74 152 Z', fill: 'url(#shipFlameGrad)', stroke: '#7a1f00', 'stroke-width': '1.5', 'stroke-linejoin': 'round', opacity: '1', style: 'transform-origin:80px 126px;transform-box:fill-box;animation:ship-flame-flicker 0.28s ease-in-out infinite;' });
  const flameCore = ctx.svg('path', 'spaceship-flamecore', { d: 'M74 127 L86 127 L82 145 L80 148 L78 145 Z', fill: '#fffbe0', opacity: '0.95', style: 'transform-origin:80px 126px;transform-box:fill-box;animation:ship-flame-flicker 0.28s ease-in-out infinite;' });
  ctx.expose('getShipRoot', () => root, 'return inner spaceship root for action animation');
  ctx.expose('getShipArt', () => art, 'return spaceship SVG art element');
  ctx.render('space_scene');
}
)(ctx); }
// <<< draw
