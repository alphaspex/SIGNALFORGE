// >>> draw
function draw(ctx) { return (
function draw(ctx) {
  (ctx) => {
    const spaceship = ctx.html('div', 'spaceship', {
      style: 'position: absolute; top: 45%; left: 48%; width: 60px; height: 60px; margin-left: -30px; margin-top: -30px;'
    });

    const svgNS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('width', '60');
    svg.setAttribute('height', '60');
    svg.setAttribute('viewBox', '0 0 60 60');

    const body = document.createElementNS(svgNS, 'path');
    body.setAttribute('d', 'M30 5 L55 25 L30 45 L5 25 Z');
    body.setAttribute('fill', '#e0e0e0');
    body.setAttribute('stroke', '#333');
    body.setAttribute('stroke-width', '2');
    svg.appendChild(body);

    const cockpit = document.createElementNS(svgNS, 'circle');
    cockpit.setAttribute('cx', '30');
    cockpit.setAttribute('cy', '25');
    cockpit.setAttribute('r', '10');
    cockpit.setAttribute('fill', '#4a90e2');
    cockpit.setAttribute('stroke', '#333');
    cockpit.setAttribute('stroke-width', '2');
    svg.appendChild(cockpit);

    const thruster = document.createElementNS(svgNS, 'rect');
    thruster.setAttribute('x', '25');
    thruster.setAttribute('y', '48');
    thruster.setAttribute('width', '10');
    thruster.setAttribute('height', '7');
    thruster.setAttribute('fill', '#ff6b6b');
    thruster.setAttribute('rx', '2');
    thruster.setAttribute('ry', '2');
    svg.appendChild(thruster);

    const finLeft = document.createElementNS(svgNS, 'path');
    finLeft.setAttribute('d', 'M5 25 L15 35 L15 15 Z');
    finLeft.setAttribute('fill', '#e0e0e0');
    finLeft.setAttribute('stroke', '#333');
    finLeft.setAttribute('stroke-width', '2');
    svg.appendChild(finLeft);

    const finRight = document.createElementNS(svgNS, 'path');
    finRight.setAttribute('d', 'M55 25 L45 35 L45 15 Z');
    finRight.setAttribute('fill', '#e0e0e0');
    finRight.setAttribute('stroke', '#333');
    finRight.setAttribute('stroke-width', '2');
    svg.appendChild(finRight);

    spaceship.appendChild(svg);
    ctx.render('space_scene');
  }(ctx);
}
)(ctx); }
// <<< draw
