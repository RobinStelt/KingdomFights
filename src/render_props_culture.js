// ---------------------------------------------------------------------------
// render_props_culture.js - religion, learning and monuments: crosses,
// steeples, domes, statues, books and the like.
// ---------------------------------------------------------------------------
'use strict';

P('cross', (ctx, g, a, z) => {
  ctx.strokeStyle = '#e8d9a8'; ctx.lineWidth = 2.2 * z;
  ctx.beginPath();
  ctx.moveTo(a.x, a.y - 4 * z); ctx.lineTo(a.x, a.y - 16 * z);
  ctx.moveTo(a.x - 4 * z, a.y - 12 * z); ctx.lineTo(a.x + 4 * z, a.y - 12 * z);
  ctx.stroke();
});
P('steeple', (ctx, g, a, z) => {
  const m = mid(g.top, g.left);
  ctx.fillStyle = '#a8a08c';
  ctx.fillRect(m.x - 5 * z, m.y - 34 * z, 10 * z, 34 * z);
  ctx.fillStyle = '#5d6470';
  ctx.beginPath();
  ctx.moveTo(m.x - 6.5 * z, m.y - 34 * z);
  ctx.lineTo(m.x, m.y - 54 * z);
  ctx.lineTo(m.x + 6.5 * z, m.y - 34 * z);
  ctx.closePath(); ctx.fill();
  a.x = m.x; a.y = m.y - 54 * z;
});
P('twinSteeples', (ctx, g, a, z) => {
  for (const t of [0.28, 0.72]) {
    const p = mid(g.top, g.left, t);
    ctx.fillStyle = '#c2bdac';
    ctx.fillRect(p.x - 5 * z, p.y - 40 * z, 10 * z, 40 * z);
    ctx.fillStyle = '#7b8590';
    ctx.beginPath();
    ctx.moveTo(p.x - 6.5 * z, p.y - 40 * z);
    ctx.lineTo(p.x, p.y - 62 * z);
    ctx.lineTo(p.x + 6.5 * z, p.y - 40 * z);
    ctx.closePath(); ctx.fill();
  }
  const c = mid(g.top, g.left, 0.5);
  a.x = c.x; a.y = c.y - 62 * z;
});
P('buttress', (ctx, g, a, z) => {
  ctx.fillStyle = '#b8b2a0';
  for (let i = 1; i <= 3; i++) {
    const p = mid(g.left, g.bottom, i / 4);
    ctx.beginPath();
    ctx.moveTo(p.x - 3 * z, p.y);
    ctx.lineTo(p.x - 8 * z, p.y + 3 * z);
    ctx.lineTo(p.x - 6 * z, p.y - 18 * z);
    ctx.lineTo(p.x - 2 * z, p.y - 22 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('dome', (ctx, g, a, z) => {
  ctx.fillStyle = '#4f8a76';
  ctx.beginPath();
  ctx.ellipse(a.x, a.y + 2 * z, g.halfW * 0.4, g.halfW * 0.34, 0, Math.PI, 0);
  ctx.fill();
  ctx.fillStyle = '#e8c14a';
  ctx.beginPath(); ctx.arc(a.x, a.y - g.halfW * 0.34, 2.5 * z, 0, Math.PI * 2); ctx.fill();
});
P('bell', (ctx, g, a, z) => {
  ctx.fillStyle = '#b9954a';
  ctx.beginPath();
  ctx.moveTo(a.x - 4 * z, a.y - 4 * z);
  ctx.quadraticCurveTo(a.x, a.y - 14 * z, a.x + 4 * z, a.y - 4 * z);
  ctx.closePath(); ctx.fill();
});
P('idol', (ctx, g, a, z) => {
  ctx.fillStyle = '#8a8371';
  ctx.fillRect(a.x - 3 * z, a.y - 12 * z, 6 * z, 12 * z);
  ctx.beginPath(); ctx.arc(a.x, a.y - 14 * z, 3.4 * z, 0, Math.PI * 2); ctx.fill();
});
P('offering', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.5);
  ctx.fillStyle = '#c8a04a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 2 * z, 4 * z, 2 * z, 0, 0, Math.PI * 2); ctx.fill();
});
P('statue', (ctx, g, a, z) => {
  ctx.fillStyle = '#e2ded0';
  ctx.fillRect(a.x - 2 * z, a.y - 14 * z, 4 * z, 14 * z);
  ctx.beginPath(); ctx.arc(a.x, a.y - 16 * z, 3 * z, 0, Math.PI * 2); ctx.fill();
});
P('masks', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom);
  ctx.fillStyle = '#e8d9a8';
  ctx.beginPath(); ctx.arc(p.x - 5 * z, p.y - 16 * z, 3.2 * z, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#8a6a3a';
  ctx.beginPath(); ctx.arc(p.x + 5 * z, p.y - 16 * z, 3.2 * z, 0, Math.PI * 2); ctx.fill();
});
P('books', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  const cols = ['#9a5a3a', '#3a5a8a', '#6a8a3a'];
  for (let i = 0; i < 3; i++) {
    ctx.fillStyle = cols[i];
    ctx.fillRect(p.x - 6 * z + i * 4 * z, p.y - 8 * z, 3.2 * z, 8 * z);
  }
});
P('bookSign', (ctx, g, a, z) => {
  ctx.fillStyle = '#e8e4d4';
  ctx.beginPath();
  ctx.moveTo(a.x - 7 * z, a.y - 6 * z);
  ctx.lineTo(a.x, a.y - 9 * z);
  ctx.lineTo(a.x + 7 * z, a.y - 6 * z);
  ctx.lineTo(a.x, a.y - 3 * z);
  ctx.closePath(); ctx.fill();
});
P('cloister', (ctx, g, a, z) => {
  ctx.strokeStyle = '#c2bdac'; ctx.lineWidth = 2 * z;
  for (let i = 1; i <= 4; i++) {
    const p = mid(g.left, g.bottom, i / 5);
    ctx.beginPath(); ctx.arc(p.x, p.y - 8 * z, 3 * z, Math.PI, 0); ctx.stroke();
  }
});
