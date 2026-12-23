// >>> draw
function draw(ctx) { return (
function draw(ctx) {
  const container = ctx.html('div', 'space-root', {
    style: 'position:fixed; inset:0; width:100vw; height:100vh; margin:0; overflow:hidden; background:#000000; background:linear-gradient(180deg,#000000 0%,#0a0a2a 50%,#000000 100%); font-family:system-ui,-apple-system,sans-serif; color:#ffffff; display:flex; align-items:center; justify-content:center; z-index:1;'
  }, '');

  const starsLayer = ctx.html('div', 'stars-layer', {
    style: 'position:absolute; inset:0; width:100%; height:100%; pointer-events:none;'
  }, '');

  const starCount = 400;
  for (let i = 0; i < starCount; i++) {
    const x = Math.random() * 100;
    const y = Math.random() * 100;
    const size = Math.random() * 1.5 + 0.5;
    const opacity = Math.random() * 0.8 + 0.2;
    const star = ctx.html('div', `star-${i}`, {
      style: `position:absolute; left:${x}%; top:${y}%; width:${size}px; height:${size}px; background:#ffffff; border-radius:50%; opacity:${opacity}; box-shadow:0 0 ${size * 3}px rgba(255,255,255,0.6);`
    }, '');
    starsLayer.appendChild(star);
  }

  container.appendChild(starsLayer);

  const content = ctx.html('div', 'space-content', {
    style: 'position:relative; z-index:1; text-align:center; padding:2rem;'
  }, `
    <h1 style="margin:0 0 0.5rem 0; font-size:clamp(2rem, 8vw, 5rem); font-weight:300; letter-spacing:0.5em; text-transform:uppercase;">SIGNALFORGE</h1>
    <p style="margin:0; font-size:clamp(1rem, 3vw, 1.5rem); opacity:0.7; letter-spacing:0.2em; text-transform:uppercase;">A quiet place among the stars</p>
  `);

  container.appendChild(content);

  ctx.render('root');
}
)(ctx); }
// <<< draw
