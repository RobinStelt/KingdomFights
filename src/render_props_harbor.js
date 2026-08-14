// ---------------------------------------------------------------------------
// render_props_harbor.js - dockside fittings: bollards, anchors, slipways,
// masts, the lighthouse lantern and its sweep.
// ---------------------------------------------------------------------------
'use strict';

P('bollard', (ctx, g, a, z) => {
  for (const t of [0.25, 0.75]) {
    const p = mid(g.left, g.bottom, t);
    ctx.fillStyle = '#5a4530';
    ctx.fillRect(p.x - 2 * z, p.y - 7 * z, 4 * z, 7 * z);
    ctx.beginPath(); ctx.arc(p.x, p.y - 7 * z, 2.6 * z, 0, Math.PI * 2); ctx.fill();
  }
});
P('anchor', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.3);
  ctx.strokeStyle = '#5a5e66'; ctx.lineWidth = 2 * z;
  ctx.beginPath();
  ctx.moveTo(p.x, p.y - 2 * z); ctx.lineTo(p.x, p.y - 14 * z);
  ctx.moveTo(p.x - 4 * z, p.y - 11 * z); ctx.lineTo(p.x + 4 * z, p.y - 11 * z);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(p.x, p.y - 4 * z, 5 * z, Math.PI * 0.15, Math.PI * 0.85);
  ctx.stroke();
});
P('slipway', (ctx, g, a, z) => {
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2 * z;
  for (let i = 1; i <= 4; i++) {
    const p1 = mid(g.left, g.top, i / 5), p2 = mid(g.bottom, g.right, i / 5);
    ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();
  }
});
P('boatHull', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.5);
  ctx.fillStyle = '#6b4a2c';
  ctx.beginPath();
  ctx.moveTo(p.x - 10 * z, p.y - 4 * z);
  ctx.quadraticCurveTo(p.x, p.y + 2 * z, p.x + 10 * z, p.y - 4 * z);
  ctx.closePath(); ctx.fill();
});
P('mast', (ctx, g, a, z) => {
  const p = { x: g.cx, y: g.cy - 2 * z };
  ctx.strokeStyle = '#5a3f26'; ctx.lineWidth = 2.2 * z;
  ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x, p.y - 34 * z); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(p.x - 9 * z, p.y - 26 * z); ctx.lineTo(p.x + 9 * z, p.y - 26 * z); ctx.stroke();
});
P('lantern', (ctx, g, a, z, col, b) => {
  const pulse = 0.55 + 0.45 * Math.abs(Math.sin(G.time * 0.9 + b.id));
  ctx.fillStyle = '#3a3630';
  ctx.fillRect(a.x - 6 * z, a.y - 12 * z, 12 * z, 12 * z);
  ctx.fillStyle = 'rgba(255,225,140,' + pulse.toFixed(2) + ')';
  ctx.fillRect(a.x - 4 * z, a.y - 10 * z, 8 * z, 8 * z);
  ctx.fillStyle = '#5d6470';
  ctx.beginPath();
  ctx.moveTo(a.x - 8 * z, a.y - 12 * z);
  ctx.lineTo(a.x, a.y - 20 * z);
  ctx.lineTo(a.x + 8 * z, a.y - 12 * z);
  ctx.closePath(); ctx.fill();
  ctx.globalAlpha = 0.16 * pulse;
  ctx.fillStyle = '#ffe08a';
  ctx.beginPath(); ctx.arc(a.x, a.y - 6 * z, 26 * z, 0, Math.PI * 2); ctx.fill();
  ctx.globalAlpha = 1;
});
P('stripes', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(200,70,60,0.55)';
  for (let i = 1; i <= 3; i++) {
    const y = a.y + i * 14 * z;
    ctx.fillRect(g.cx - g.halfW * 0.26, y, g.halfW * 0.52, 4 * z);
  }
});
P('spiceSacks', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.4);
  const cols = ['#c07a3a', '#8a4a2a', '#c8a04a'];
  for (let i = 0; i < 3; i++) {
    ctx.fillStyle = cols[i];
    ctx.beginPath();
    ctx.ellipse(p.x - 6 * z + i * 6 * z, p.y - 3.5 * z, 3 * z, 4 * z, 0, 0, Math.PI * 2);
    ctx.fill();
  }
});
