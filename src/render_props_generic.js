// ---------------------------------------------------------------------------
// render_props_generic.js - generic building fittings: chimneys, windows,
// doors, crates and the other fixtures shared across many building types.
// ---------------------------------------------------------------------------
'use strict';

P('chimney', (ctx, g, a, z, col, b) => {
  const x = g.cx + g.halfW * 0.42, y = a.y + 6 * z;
  ctx.fillStyle = '#7d6a58';
  ctx.fillRect(x - 3 * z, y - 18 * z, 6 * z, 20 * z);
  ctx.fillStyle = '#5d4e40';
  ctx.fillRect(x - 4 * z, y - 20 * z, 8 * z, 3 * z);
  b._smokeX = x; b._smokeY = y - 21 * z;
});
P('chimneyBig', (ctx, g, a, z, col, b) => {
  const x = g.cx + g.halfW * 0.40, y = a.y + 8 * z;
  ctx.fillStyle = '#6b5a4a';
  ctx.beginPath();
  ctx.moveTo(x - 6 * z, y);
  ctx.lineTo(x - 4 * z, y - 34 * z);
  ctx.lineTo(x + 4 * z, y - 34 * z);
  ctx.lineTo(x + 6 * z, y);
  ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#4a3d33';
  ctx.fillRect(x - 5.5 * z, y - 37 * z, 11 * z, 3.5 * z);
  b._smokeX = x; b._smokeY = y - 38 * z;
});
P('smoke', (ctx, g, a, z, col, b) => {
  if (!busy(b)) return;                       // an idle works stops smoking
  const x = b._smokeX !== undefined ? b._smokeX : g.cx;
  const y = b._smokeY !== undefined ? b._smokeY : a.y;
  const t = G.time * 0.5 + b.id * 0.37;
  for (let i = 0; i < 4; i++) {
    const k = (t + i * 0.25) % 1;
    ctx.globalAlpha = 0.4 * (1 - k);
    ctx.fillStyle = '#c8c4be';
    ctx.beginPath();
    ctx.arc(x + Math.sin(k * 5 + i) * 4 * z, y - k * 26 * z, (2 + k * 5) * z, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
});
P('steam', (ctx, g, a, z, col, b) => {
  const t = G.time * 0.4 + b.id;
  for (let i = 0; i < 3; i++) {
    const k = (t + i * 0.33) % 1;
    ctx.globalAlpha = 0.3 * (1 - k);
    ctx.fillStyle = '#e8f2f6';
    ctx.beginPath();
    ctx.arc(g.cx, a.y - k * 18 * z, (3 + k * 5) * z, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.globalAlpha = 1;
});
P('banner', (ctx, g, a, z, col) => {
  ctx.fillStyle = '#e8e2d2';
  ctx.fillRect(a.x - 1 * z, a.y - 26 * z, 2 * z, 26 * z);
  ctx.fillStyle = col;
  ctx.beginPath();
  ctx.moveTo(a.x + 1 * z, a.y - 26 * z);
  ctx.lineTo(a.x + 15 * z, a.y - 21 * z);
  ctx.lineTo(a.x + 1 * z, a.y - 16 * z);
  ctx.closePath(); ctx.fill();
});
P('window', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(250,225,150,0.75)';
  const p = mid(g.left, g.bottom);
  ctx.fillRect(p.x - 2 * z, p.y - 12 * z, 4 * z, 5 * z);
});
P('windowRow', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(250,225,150,0.75)';
  for (let i = 1; i <= 3; i++) {
    const p = mid(g.left, g.bottom, i / 4);
    ctx.fillRect(p.x - 2 * z, p.y - 16 * z, 3.5 * z, 5 * z);
    const q = mid(g.bottom, g.right, i / 4);
    ctx.fillRect(q.x - 2 * z, q.y - 16 * z, 3.5 * z, 5 * z);
  }
});
P('archWindow', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(250,220,140,0.7)';
  const p = mid(g.left, g.bottom);
  ctx.beginPath();
  ctx.moveTo(p.x - 3 * z, p.y - 8 * z);
  ctx.lineTo(p.x - 3 * z, p.y - 15 * z);
  ctx.arc(p.x, p.y - 15 * z, 3 * z, Math.PI, 0);
  ctx.lineTo(p.x + 3 * z, p.y - 8 * z);
  ctx.closePath(); ctx.fill();
});
P('roseWindow', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom);
  ctx.fillStyle = 'rgba(180,200,240,0.85)';
  ctx.beginPath(); ctx.arc(p.x, p.y - 22 * z, 6 * z, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#8a8371'; ctx.lineWidth = 1;
  for (let i = 0; i < 6; i++) {
    ctx.beginPath();
    ctx.moveTo(p.x, p.y - 22 * z);
    ctx.lineTo(p.x + Math.cos(i) * 6 * z, p.y - 22 * z + Math.sin(i) * 6 * z);
    ctx.stroke();
  }
});
P('doorBig', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom);
  ctx.fillStyle = '#4a3826';
  ctx.fillRect(p.x - 5 * z, p.y - 14 * z, 10 * z, 14 * z);
});
P('doorSmall', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom);
  ctx.fillStyle = '#4a3826';
  ctx.fillRect(p.x - 3 * z, p.y - 10 * z, 6 * z, 10 * z);
});
P('beams', (ctx, g, a, z) => {
  ctx.strokeStyle = '#5a4530';
  ctx.lineWidth = 1.8 * z;
  for (let i = 1; i <= 3; i++) {
    const p = mid(g.left, g.bottom, i / 4), q = mid(g.bottom, g.right, i / 4);
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x, p.y - 20 * z); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(q.x, q.y); ctx.lineTo(q.x, q.y - 20 * z); ctx.stroke();
  }
});
P('columns', (ctx, g, a, z) => {
  for (let i = 1; i <= 3; i++) {
    const p = mid(g.left, g.bottom, i / 4);
    ctx.fillStyle = '#ded8c6';
    ctx.fillRect(p.x - 2.2 * z, p.y - 22 * z, 4.4 * z, 22 * z);
    ctx.fillStyle = '#c2bdac';
    ctx.fillRect(p.x - 3.2 * z, p.y - 24 * z, 6.4 * z, 2.4 * z);
  }
});
P('ventSlits', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(30,22,14,0.6)';
  for (let i = 1; i <= 3; i++) {
    const p = mid(g.left, g.bottom, i / 4);
    ctx.fillRect(p.x - 1 * z, p.y - 18 * z, 2 * z, 8 * z);
  }
});
P('crates', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.3);
  ctx.fillStyle = '#8a6a44';
  for (let i = 0; i < 2; i++) {
    ctx.fillRect(p.x - 7 * z + i * 8 * z, p.y - 7 * z, 6.5 * z, 6.5 * z);
    ctx.strokeStyle = '#5a4530'; ctx.lineWidth = 1;
    ctx.strokeRect(p.x - 7 * z + i * 8 * z, p.y - 7 * z, 6.5 * z, 6.5 * z);
  }
});
P('sacks', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.35);
  ctx.fillStyle = '#c8b88a';
  for (let i = 0; i < 3; i++) {
    ctx.beginPath();
    ctx.ellipse(p.x - 6 * z + i * 6 * z, p.y - 3.5 * z, 3.2 * z, 4.2 * z, 0, 0, Math.PI * 2);
    ctx.fill();
  }
});
P('stalls', (ctx, g, a, z, col) => {
  const stripes = ['#c85a4a', '#4a7ac8', '#c8a04a'];
  for (let i = 0; i < 3; i++) {
    const p = mid(g.left, g.bottom, 0.22 + i * 0.28);
    ctx.fillStyle = '#7a5a35';
    ctx.fillRect(p.x - 7 * z, p.y - 9 * z, 14 * z, 2 * z);
    ctx.fillStyle = stripes[i];
    ctx.beginPath();
    ctx.moveTo(p.x - 9 * z, p.y - 9 * z);
    ctx.lineTo(p.x, p.y - 16 * z);
    ctx.lineTo(p.x + 9 * z, p.y - 9 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('signBoard', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.75);
  ctx.strokeStyle = '#5a4530'; ctx.lineWidth = 1.4 * z;
  ctx.beginPath(); ctx.moveTo(p.x, p.y - 16 * z); ctx.lineTo(p.x + 7 * z, p.y - 16 * z); ctx.stroke();
  ctx.fillStyle = '#8a5f33';
  ctx.fillRect(p.x + 4 * z, p.y - 14 * z, 7 * z, 6 * z);
});
P('hammerSign', (ctx, g, a, z) => {
  ctx.strokeStyle = '#c8b088'; ctx.lineWidth = 2 * z;
  ctx.beginPath(); ctx.moveTo(a.x - 4 * z, a.y - 4 * z); ctx.lineTo(a.x + 3 * z, a.y - 12 * z); ctx.stroke();
  ctx.fillStyle = '#9aa0aa';
  ctx.fillRect(a.x + 1 * z, a.y - 16 * z, 6 * z, 4 * z);
});
P('scales', (ctx, g, a, z) => {
  ctx.strokeStyle = '#c8b088'; ctx.lineWidth = 1.4 * z;
  ctx.beginPath();
  ctx.moveTo(a.x, a.y - 3 * z); ctx.lineTo(a.x, a.y - 14 * z);
  ctx.moveTo(a.x - 7 * z, a.y - 14 * z); ctx.lineTo(a.x + 7 * z, a.y - 14 * z);
  ctx.moveTo(a.x - 7 * z, a.y - 14 * z); ctx.lineTo(a.x - 7 * z, a.y - 9 * z);
  ctx.moveTo(a.x + 7 * z, a.y - 14 * z); ctx.lineTo(a.x + 7 * z, a.y - 9 * z);
  ctx.stroke();
  ctx.fillStyle = '#c8a04a';
  ctx.beginPath(); ctx.ellipse(a.x - 7 * z, a.y - 8 * z, 3 * z, 1.4 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.beginPath(); ctx.ellipse(a.x + 7 * z, a.y - 8 * z, 3 * z, 1.4 * z, 0, 0, Math.PI * 2); ctx.fill();
});
P('crossRed', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom);
  ctx.fillStyle = '#d04a4a';
  ctx.fillRect(p.x - 1.8 * z, p.y - 18 * z, 3.6 * z, 11 * z);
  ctx.fillRect(p.x - 5 * z, p.y - 14.5 * z, 10 * z, 3.6 * z);
});
P('ladder', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.5);
  ctx.strokeStyle = '#8a6a44'; ctx.lineWidth = 1.4 * z;
  ctx.beginPath();
  ctx.moveTo(p.x - 3 * z, p.y); ctx.lineTo(p.x - 3 * z, p.y - 18 * z);
  ctx.moveTo(p.x + 3 * z, p.y); ctx.lineTo(p.x + 3 * z, p.y - 18 * z);
  for (let i = 1; i < 5; i++) {
    ctx.moveTo(p.x - 3 * z, p.y - i * 4 * z); ctx.lineTo(p.x + 3 * z, p.y - i * 4 * z);
  }
  ctx.stroke();
});
P('bucket', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.4);
  ctx.fillStyle = '#6a6a72';
  ctx.beginPath();
  ctx.moveTo(p.x - 3 * z, p.y - 5 * z);
  ctx.lineTo(p.x + 3 * z, p.y - 5 * z);
  ctx.lineTo(p.x + 2 * z, p.y);
  ctx.lineTo(p.x - 2 * z, p.y);
  ctx.closePath(); ctx.fill();
});
P('basin', (ctx, g, a, z) => {
  const p = { x: g.cx, y: g.cy + g.halfH * 0.25 };
  ctx.fillStyle = '#9fd0d8';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 3 * z, 11 * z, 6 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#c2bdac'; ctx.lineWidth = 1.8 * z; ctx.stroke();
});
P('wellHead', (ctx, g, a, z) => {
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2 * z;
  ctx.beginPath();
  ctx.moveTo(g.cx - 6 * z, a.y + 2 * z); ctx.lineTo(g.cx - 6 * z, a.y - 12 * z);
  ctx.moveTo(g.cx + 6 * z, a.y + 2 * z); ctx.lineTo(g.cx + 6 * z, a.y - 12 * z);
  ctx.stroke();
  ctx.fillStyle = '#8a6238';
  ctx.beginPath();
  ctx.moveTo(g.cx - 9 * z, a.y - 12 * z);
  ctx.lineTo(g.cx, a.y - 19 * z);
  ctx.lineTo(g.cx + 9 * z, a.y - 12 * z);
  ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#2a4a5a';
  ctx.beginPath(); ctx.ellipse(g.cx, a.y + 1 * z, 6 * z, 3 * z, 0, 0, Math.PI * 2); ctx.fill();
});
P('fireBowl', (ctx, g, a, z, col, b) => {
  const p = mid(g.bottom, g.right, 0.35);
  ctx.fillStyle = '#4a3a2a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 1 * z, 4 * z, 2 * z, 0, 0, Math.PI * 2); ctx.fill();
  const flick = 1 + Math.sin(G.time * 6 + b.id) * 0.25;
  ctx.fillStyle = '#ff8a3a';
  ctx.beginPath();
  ctx.moveTo(p.x - 2.5 * z, p.y - 2 * z);
  ctx.lineTo(p.x, p.y - (7 * flick) * z);
  ctx.lineTo(p.x + 2.5 * z, p.y - 2 * z);
  ctx.closePath(); ctx.fill();
});
P('garden', (ctx, g, a, z) => {
  ctx.fillStyle = '#4e7a3a';
  for (let i = 1; i <= 3; i++) {
    const p = mid(g.bottom, g.right, i / 4);
    ctx.beginPath(); ctx.arc(p.x, p.y - 2 * z, 3 * z, 0, Math.PI * 2); ctx.fill();
  }
});
