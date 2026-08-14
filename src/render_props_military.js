// ---------------------------------------------------------------------------
// render_props_military.js - fortifications and barracks fittings:
// battlements, arrow slits, the portcullis, siege-workshop gear.
// ---------------------------------------------------------------------------
'use strict';

P('battlement', (ctx, g, a, z) => {
  const sg = a.sg || g;
  const pts = [[sg.left, sg.top], [sg.top, sg.right], [sg.right, sg.bottom], [sg.bottom, sg.left]];
  const h = a.y;
  ctx.fillStyle = '#9a9284';
  for (const [p1, p2] of pts) {
    for (let i = 0; i < 4; i++) {
      const p = mid(p1, p2, 0.12 + i * 0.25);
      ctx.fillRect(p.x - 2.6 * z, h - (p1.y - p2.y) * 0 - 6 * z + (p.y - (p1.y + p2.y) / 2) * 0, 5.2 * z, 6 * z);
    }
  }
});
P('crenels', (ctx, g, a, z) => {
  ctx.fillStyle = '#9a9284';
  for (let i = 0; i < 3; i++) {
    const p = mid(g.left, g.top, 0.2 + i * 0.3);
    ctx.fillRect(p.x - 2.4 * z, a.y - 5 * z, 4.8 * z, 5 * z);
  }
});
P('stakes', (ctx, g, a, z) => {
  ctx.fillStyle = '#8a6a44';
  for (let i = 0; i < 4; i++) {
    const p = mid(g.left, g.top, 0.15 + i * 0.24);
    ctx.beginPath();
    ctx.moveTo(p.x - 2 * z, a.y + 2 * z);
    ctx.lineTo(p.x, a.y - 5 * z);
    ctx.lineTo(p.x + 2 * z, a.y + 2 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('arrowSlits', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(20,16,12,0.8)';
  for (let i = 1; i <= 2; i++) {
    const p = mid(g.left, g.bottom, i / 3);
    ctx.fillRect(p.x - 1.2 * z, p.y - 20 * z, 2.4 * z, 7 * z);
    const q = mid(g.bottom, g.right, i / 3);
    ctx.fillRect(q.x - 1.2 * z, q.y - 20 * z, 2.4 * z, 7 * z);
  }
});
P('portcullis', (ctx, g, a, z) => {
  ctx.strokeStyle = '#5a5e66'; ctx.lineWidth = 1.4 * z;
  for (let i = -2; i <= 2; i++) {
    ctx.beginPath();
    ctx.moveTo(g.cx + i * 3 * z, g.cy - 2 * z);
    ctx.lineTo(g.cx + i * 3 * z, g.cy - 16 * z);
    ctx.stroke();
  }
});
P('turrets', (ctx, g, a, z) => {
  const sg = a.sg || g;
  for (const c of [sg.top, sg.right, sg.bottom, sg.left]) {
    const h = a.y - c.y;
    ctx.fillStyle = '#a8a094';
    ctx.fillRect(c.x - 5 * z, c.y - (g.cy - a.y) - 8 * z, 10 * z, (g.cy - a.y) + 8 * z);
    ctx.fillStyle = '#7b8590';
    ctx.beginPath();
    ctx.moveTo(c.x - 7 * z, c.y - (g.cy - a.y) - 8 * z);
    ctx.lineTo(c.x, c.y - (g.cy - a.y) - 22 * z);
    ctx.lineTo(c.x + 7 * z, c.y - (g.cy - a.y) - 8 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('lookout', (ctx, g, a, z) => {
  ctx.fillStyle = '#8a7049';
  ctx.fillRect(a.x - 8 * z, a.y - 4 * z, 16 * z, 4 * z);
});
P('cannon', (ctx, g, a, z, col, b) => {
  ctx.fillStyle = '#3a3e46';
  ctx.beginPath();
  ctx.moveTo(a.x - 2 * z, a.y - 4 * z);
  ctx.lineTo(a.x + 14 * z, a.y - 9 * z);
  ctx.lineTo(a.x + 14 * z, a.y - 5 * z);
  ctx.lineTo(a.x - 2 * z, a.y - 1 * z);
  ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#5a5e66';
  ctx.beginPath(); ctx.arc(a.x - 2 * z, a.y - 3 * z, 4 * z, 0, Math.PI * 2); ctx.fill();
});
P('weaponRack', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.35);
  ctx.strokeStyle = '#7a5a35'; ctx.lineWidth = 1.4 * z;
  ctx.beginPath(); ctx.moveTo(p.x - 7 * z, p.y - 12 * z); ctx.lineTo(p.x + 7 * z, p.y - 12 * z); ctx.stroke();
  ctx.strokeStyle = '#c0c6d0'; ctx.lineWidth = 1.6 * z;
  for (let i = 0; i < 4; i++) {
    ctx.beginPath();
    ctx.moveTo(p.x - 6 * z + i * 4 * z, p.y - 1 * z);
    ctx.lineTo(p.x - 5 * z + i * 4 * z, p.y - 15 * z);
    ctx.stroke();
  }
});
P('trainingPost', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.35);
  ctx.fillStyle = '#7a5a35';
  ctx.fillRect(p.x - 2 * z, p.y - 14 * z, 4 * z, 14 * z);
  ctx.fillRect(p.x - 7 * z, p.y - 12 * z, 14 * z, 3 * z);
});
P('targets', (ctx, g, a, z) => {
  for (let i = 0; i < 3; i++) {
    const p = mid(g.left, g.bottom, 0.22 + i * 0.28);
    ctx.fillStyle = '#d9c48a';
    ctx.beginPath(); ctx.arc(p.x, p.y - 8 * z, 4.5 * z, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#c03a3a';
    ctx.beginPath(); ctx.arc(p.x, p.y - 8 * z, 2.4 * z, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#e8e2d2';
    ctx.beginPath(); ctx.arc(p.x, p.y - 8 * z, 1 * z, 0, Math.PI * 2); ctx.fill();
  }
});
P('ramFrame', (ctx, g, a, z) => {
  const p = { x: g.cx, y: g.cy - 2 * z };
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2.2 * z;
  ctx.beginPath();
  ctx.moveTo(p.x - 10 * z, p.y); ctx.lineTo(p.x - 6 * z, p.y - 14 * z);
  ctx.moveTo(p.x + 10 * z, p.y); ctx.lineTo(p.x + 6 * z, p.y - 14 * z);
  ctx.moveTo(p.x - 6 * z, p.y - 14 * z); ctx.lineTo(p.x + 6 * z, p.y - 14 * z);
  ctx.stroke();
  ctx.fillStyle = '#5a4530';
  ctx.fillRect(p.x - 9 * z, p.y - 8 * z, 18 * z, 3.4 * z);
  ctx.fillStyle = '#4a4e56';
  ctx.fillRect(p.x + 8 * z, p.y - 9 * z, 4 * z, 5 * z);
});
P('wheelStack', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.35);
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 1.6 * z;
  for (let i = 0; i < 2; i++) {
    ctx.beginPath(); ctx.arc(p.x + i * 8 * z, p.y - 5 * z, 4.4 * z, 0, Math.PI * 2); ctx.stroke();
  }
});
