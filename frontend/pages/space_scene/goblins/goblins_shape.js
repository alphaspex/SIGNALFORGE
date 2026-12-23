// >>> draw
function draw(ctx) { return (
(ctx) => {
  const container = ctx.html('div', 'goblins-container', { style: 'position:relative;width:40px;height:40px;left:45%;top:90%;' });
  const goblin1 = ctx.html('div', 'goblin-1', { class: 'goblin', style: 'position:absolute;width:40px;height:40px;left:0;top:0;' });
  const goblin2 = ctx.html('div', 'goblin-2', { class: 'goblin', style: 'position:absolute;width:40px;height:40px;left:0;top:0;' });
  container.appendChild(goblin1);
  container.appendChild(goblin2);
  ctx.render('followers');
}
)(ctx); }
// <<< draw
