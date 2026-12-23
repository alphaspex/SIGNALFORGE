// >>> draw
function draw(ctx) { return (
function draw(ctx) {
  const container = ctx.html('div', 'goblins-container', { style: 'position:relative;width:40px;height:40px;left:45%;top:90%;' });
  const goblin1 = ctx.svg('svg', 'goblin-1', { class: 'goblin', style: 'position:absolute;width:40px;height:40px;left:0;top:0;', viewBox: '0 0 40 40', xmlns: 'http://www.w3.org/2000/svg' }, '<circle cx="20" cy="20" r="18" fill="#4a9e2d"/><circle cx="14" cy="16" r="3" fill="#222"/><circle cx="26" cy="16" r="3" fill="#222"/><path d="M 16 26 Q 20 30 24 26" fill="none" stroke="#222" stroke-width="2" stroke-linecap="round"/>');
  const goblin2 = ctx.svg('svg', 'goblin-2', { class: 'goblin', style: 'position:absolute;width:40px;height:40px;left:0;top:0;', viewBox: '0 0 40 40', xmlns: 'http://www.w3.org/2000/svg' }, '<circle cx="20" cy="20" r="18" fill="#4a9e2d"/><circle cx="14" cy="16" r="3" fill="#222"/><circle cx="26" cy="16" r="3" fill="#222"/><path d="M 16 26 Q 20 30 24 26" fill="none" stroke="#222" stroke-width="2" stroke-linecap="round"/>');
  container.appendChild(goblin1);
  container.appendChild(goblin2);
  ctx.render('followers');
  ctx.expose('getGoblinElement', (id) => document.getElementById(id), 'Return the goblin DOM element by id');
}
)(ctx); }
// <<< draw
