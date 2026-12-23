// >>> draw
function draw(ctx) { return (
(ctx) => {
  const el = ctx.html('div', 'spaceship', {
    style: 'position: absolute; top: 45%; left: 48%; width: 60px; height: 60px; margin-left: -30px; margin-top: -30px; background: #e0e0e0; border-radius: 50%; box-shadow: 0 0 10px rgba(0,0,0,0.3); overflow: hidden;'
  });
  const cockpit = ctx.html('div', 'cockpit', {
    style: 'position: absolute; top: 15px; left: 15px; width: 30px; height: 30px; background: #4a90e2; border-radius: 50%;'
  });
  const thruster = ctx.html('div', 'thruster', {
    style: 'position: absolute; bottom: 5px; left: 20px; width: 20px; height: 10px; background: #ff6b6b; border-radius: 0 0 5px 5px;'
  });
  el.appendChild(cockpit);
  el.appendChild(thruster);
  ctx.render('space_scene');
}
)(ctx); }
// <<< draw
