// >>> draw
function draw(ctx) { return (
(ctx) => { const el = ctx.html('div', 'space-bg', { style: 'position:fixed;left:0;top:0;width:100%;height:100%;inset:0;background:#000000;background-image:radial-gradient(white, rgba(255,255,255,.2) 2px, transparent 40px),radial-gradient(white, rgba(255,255,255,.15) 1px, transparent 30px),radial-gradient(white, rgba(255,255,255,.1) 2px, transparent 40px);background-size:550px 550px,350px 350px,250px 250px;background-position:0 0,40px 60px,130px 270px;background-repeat:repeat;z-index:0;pointer-events:none;opacity:1;margin:0;padding:0;border:0;' }, ''); ctx.render('space_scene'); }
)(ctx); }
// <<< draw
