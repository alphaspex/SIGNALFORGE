// >>> draw
function draw(ctx) { return (
function draw(ctx) {
  (ctx) => {
    const container = ctx.html('div', 'space-animation-container', {
      id: 'space-animation-container',
      style: 'position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; overflow: hidden; pointer-events: none; z-index: 10;'
    });

    const spaceship = ctx.html('div', 'spaceship', {
      id: 'spaceship',
      style: 'position: absolute; top: 50%; left: 50%; width: 60px; height: 60px; background: #ffd700; border-radius: 50%; pointer-events: none; animation: spaceshipLoop 8s linear infinite;'
    });

    const goblin1 = ctx.html('div', 'goblin-1', {
      id: 'goblin-1',
      style: 'position: absolute; top: 30%; left: 10%; width: 40px; height: 40px; background: #ff6b6b; border-radius: 50%; pointer-events: none; animation: goblinLoop1 6s linear infinite;'
    });

    const goblin2 = ctx.html('div', 'goblin-2', {
      id: 'goblin-2',
      style: 'position: absolute; top: 70%; left: 80%; width: 40px; height: 40px; background: #4ecdc4; border-radius: 50%; pointer-events: none; animation: goblinLoop2 7s linear infinite;'
    });

    const style = document.createElement('style');
    style.textContent = `
      @keyframes spaceshipLoop {
        0% { transform: translate(-50%, -50%) translateX(-100vw); }
        100% { transform: translate(-50%, -50%) translateX(200vw); }
      }
      @keyframes goblinLoop1 {
        0% { transform: translateX(-100vw); }
        100% { transform: translateX(200vw); }
      }
      @keyframes goblinLoop2 {
        0% { transform: translateX(-100vw); }
        100% { transform: translateX(200vw); }
      }
    `;
    document.head.appendChild(style);

    container.appendChild(spaceship);
    container.appendChild(goblin1);
    container.appendChild(goblin2);

    ctx.render('root');
  }(ctx);
}
)(ctx); }
// <<< draw
