// ---------------------------------------------------------------------------
// render_props.js - the details that say what a building is for
//
// A prop draws one piece of visual evidence: a smoking chimney, a turning
// windmill, an anvil being struck, a winding frame over a mine shaft. Several
// of them read the building's production status, so an idle workshop visibly
// stops working -- the kiln goes dark, the sails stand still, the smoke stops.
// ---------------------------------------------------------------------------
'use strict';

const PROPS = {};
function P(name, fn) { PROPS[name] = fn; }

const busy = (b) => !b.status || b.status === 'ok';

// ===========================================================================
// Generic building fittings
// ===========================================================================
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

// ===========================================================================
// Religion, learning, monuments
// ===========================================================================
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

// ===========================================================================
// Industry
// ===========================================================================
P('windmill', (ctx, g, a, z, col, b) => {
  const spin = busy(b) ? G.time * 1.1 + b.id : b.id;
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2.4 * z;
  for (let i = 0; i < 4; i++) {
    const ang = spin + i * (Math.PI / 2);
    const dx = Math.cos(ang) * 20 * z, dy = Math.sin(ang) * 12 * z;
    ctx.beginPath();
    ctx.moveTo(a.x, a.y + 2 * z);
    ctx.lineTo(a.x + dx, a.y + 2 * z + dy);
    ctx.stroke();
    ctx.fillStyle = 'rgba(232,226,210,0.85)';
    ctx.beginPath();
    ctx.ellipse(a.x + dx * 0.7, a.y + 2 * z + dy * 0.7, 4.5 * z, 2.6 * z, ang, 0, Math.PI * 2);
    ctx.fill();
  }
  ctx.fillStyle = '#4a3826';
  ctx.beginPath(); ctx.arc(a.x, a.y + 2 * z, 2.6 * z, 0, Math.PI * 2); ctx.fill();
});
P('waterWheel', (ctx, g, a, z, col, b) => {
  const p = mid(g.left, g.bottom, 0.25);
  const spin = busy(b) ? G.time * 0.8 + b.id : b.id;
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2 * z;
  ctx.beginPath(); ctx.arc(p.x, p.y - 8 * z, 9 * z, 0, Math.PI * 2); ctx.stroke();
  for (let i = 0; i < 8; i++) {
    const ang = spin + i * (Math.PI / 4);
    ctx.beginPath();
    ctx.moveTo(p.x, p.y - 8 * z);
    ctx.lineTo(p.x + Math.cos(ang) * 9 * z, p.y - 8 * z + Math.sin(ang) * 9 * z);
    ctx.stroke();
  }
});
P('kilnSmall', (ctx, g, a, z, col, b) => {
  const p = mid(g.bottom, g.right, 0.35);
  ctx.fillStyle = '#8a5a3a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 6 * z, 8 * z, 9 * z, 0, Math.PI, 0); ctx.fill();
  ctx.fillStyle = busy(b) ? '#ff9a3a' : '#3a2a1a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 4 * z, 3 * z, 2.4 * z, 0, 0, Math.PI * 2); ctx.fill();
  b._smokeX = p.x; b._smokeY = p.y - 16 * z;
});
P('kilnBig', (ctx, g, a, z, col, b) => {
  const p = { x: g.cx, y: g.cy - 2 * z };
  ctx.fillStyle = '#96543a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 10 * z, 14 * z, 16 * z, 0, Math.PI, 0); ctx.fill();
  ctx.fillStyle = '#7a4230';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 10 * z, 14 * z, 4 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = busy(b) ? '#ffab3a' : '#33231a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 6 * z, 5 * z, 4 * z, 0, 0, Math.PI * 2); ctx.fill();
  b._smokeX = p.x; b._smokeY = p.y - 28 * z;
});
P('furnaceGlow', (ctx, g, a, z, col, b) => {
  const p = mid(g.left, g.bottom, 0.5);
  const hot = busy(b);
  ctx.fillStyle = hot ? '#ff8a2a' : '#2a2018';
  ctx.beginPath();
  ctx.moveTo(p.x - 5 * z, p.y - 2 * z);
  ctx.lineTo(p.x - 4 * z, p.y - 12 * z);
  ctx.lineTo(p.x + 4 * z, p.y - 12 * z);
  ctx.lineTo(p.x + 5 * z, p.y - 2 * z);
  ctx.closePath(); ctx.fill();
  if (hot) {
    ctx.fillStyle = 'rgba(255,180,80,0.28)';
    ctx.beginPath(); ctx.arc(p.x, p.y - 7 * z, 11 * z, 0, Math.PI * 2); ctx.fill();
  }
});
P('anvil', (ctx, g, a, z, col, b) => {
  const p = mid(g.bottom, g.right, 0.35);
  ctx.fillStyle = '#4a4e56';
  ctx.fillRect(p.x - 5 * z, p.y - 7 * z, 10 * z, 3.4 * z);
  ctx.fillRect(p.x - 2 * z, p.y - 4 * z, 4 * z, 4 * z);
  ctx.beginPath();
  ctx.moveTo(p.x + 5 * z, p.y - 7 * z);
  ctx.lineTo(p.x + 10 * z, p.y - 5.5 * z);
  ctx.lineTo(p.x + 5 * z, p.y - 3.6 * z);
  ctx.closePath(); ctx.fill();
  if (!busy(b)) return;
  const t = (G.time * 2.2 + b.id) % 1;
  const lift = Math.abs(Math.sin(t * Math.PI)) * 8 * z;
  ctx.strokeStyle = '#7a5a35'; ctx.lineWidth = 1.8 * z;
  ctx.beginPath();
  ctx.moveTo(p.x - 4 * z, p.y - 10 * z - lift);
  ctx.lineTo(p.x + 2 * z, p.y - 14 * z - lift);
  ctx.stroke();
  ctx.fillStyle = '#5a5e66';
  ctx.fillRect(p.x + 1 * z, p.y - 17 * z - lift, 5 * z, 4 * z);
  if (t > 0.9) {
    ctx.fillStyle = 'rgba(255,210,120,0.85)';
    ctx.beginPath(); ctx.arc(p.x, p.y - 8 * z, 4 * z, 0, Math.PI * 2); ctx.fill();
  }
});
P('tools', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.3);
  ctx.strokeStyle = '#8a6a44'; ctx.lineWidth = 1.6 * z;
  ctx.beginPath();
  ctx.moveTo(p.x - 4 * z, p.y - 2 * z); ctx.lineTo(p.x - 2 * z, p.y - 12 * z);
  ctx.moveTo(p.x + 3 * z, p.y - 2 * z); ctx.lineTo(p.x + 5 * z, p.y - 12 * z);
  ctx.stroke();
  ctx.fillStyle = '#b0b6c0';
  ctx.fillRect(p.x - 4 * z, p.y - 15 * z, 5 * z, 3.4 * z);
  ctx.fillRect(p.x + 3 * z, p.y - 15 * z, 4 * z, 3 * z);
});
P('swords', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.3);
  ctx.strokeStyle = '#c0c6d0'; ctx.lineWidth = 2 * z;
  for (let i = 0; i < 3; i++) {
    ctx.beginPath();
    ctx.moveTo(p.x - 5 * z + i * 5 * z, p.y - 2 * z);
    ctx.lineTo(p.x - 4 * z + i * 5 * z, p.y - 15 * z);
    ctx.stroke();
  }
});
P('shield', (ctx, g, a, z, col) => {
  const p = mid(g.left, g.bottom, 0.35);
  ctx.fillStyle = col;
  ctx.beginPath();
  ctx.moveTo(p.x - 5 * z, p.y - 16 * z);
  ctx.lineTo(p.x + 5 * z, p.y - 16 * z);
  ctx.lineTo(p.x + 5 * z, p.y - 8 * z);
  ctx.lineTo(p.x, p.y - 3 * z);
  ctx.lineTo(p.x - 5 * z, p.y - 8 * z);
  ctx.closePath(); ctx.fill();
  ctx.strokeStyle = '#8a92a0'; ctx.lineWidth = 1.4; ctx.stroke();
});
P('loom', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.4);
  ctx.strokeStyle = '#7a5a35'; ctx.lineWidth = 1.6 * z;
  ctx.strokeRect(p.x - 6 * z, p.y - 14 * z, 12 * z, 12 * z);
  ctx.strokeStyle = 'rgba(232,226,210,0.8)'; ctx.lineWidth = 1;
  for (let i = 1; i < 5; i++) {
    ctx.beginPath();
    ctx.moveTo(p.x - 6 * z + i * 2.4 * z, p.y - 14 * z);
    ctx.lineTo(p.x - 6 * z + i * 2.4 * z, p.y - 2 * z);
    ctx.stroke();
  }
});
P('clothLine', (ctx, g, a, z, col, b) => {
  const p1 = mid(g.bottom, g.right, 0.2), p2 = mid(g.bottom, g.right, 0.85);
  ctx.strokeStyle = '#8a7a5a'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(p1.x, p1.y - 14 * z); ctx.lineTo(p2.x, p2.y - 14 * z); ctx.stroke();
  const cols = ['#c8b498', '#7a8ac0', '#b06a6a'];
  for (let i = 0; i < 3; i++) {
    const p = mid(p1, p2, 0.25 + i * 0.25);
    const sway = Math.sin(G.time * 1.4 + i + b.id) * 1.4 * z;
    ctx.fillStyle = cols[i];
    ctx.beginPath();
    ctx.moveTo(p.x - 3 * z, p.y - 14 * z);
    ctx.lineTo(p.x + 3 * z, p.y - 14 * z);
    ctx.lineTo(p.x + 3 * z + sway, p.y - 5 * z);
    ctx.lineTo(p.x - 3 * z + sway, p.y - 5 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('spools', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.35);
  const cols = ['#b06a6a', '#6a8ac0', '#c8b498'];
  for (let i = 0; i < 3; i++) {
    ctx.fillStyle = cols[i];
    ctx.beginPath(); ctx.arc(p.x - 5 * z + i * 5 * z, p.y - 3 * z, 2.6 * z, 0, Math.PI * 2); ctx.fill();
  }
});
P('bigSail', (ctx, g, a, z) => {
  ctx.fillStyle = '#e8e2d2';
  ctx.beginPath();
  ctx.moveTo(a.x - 12 * z, a.y - 2 * z);
  ctx.quadraticCurveTo(a.x, a.y - 22 * z, a.x + 12 * z, a.y - 2 * z);
  ctx.closePath(); ctx.fill();
  ctx.strokeStyle = '#b8b0a0'; ctx.lineWidth = 1; ctx.stroke();
});
P('ropeWalk', (ctx, g, a, z) => {
  ctx.strokeStyle = '#b8a06a'; ctx.lineWidth = 1.6 * z;
  for (let i = 1; i <= 3; i++) {
    const p1 = mid(g.left, g.top, i / 4), p2 = mid(g.bottom, g.right, i / 4);
    ctx.beginPath(); ctx.moveTo(p1.x, p1.y - 6 * z); ctx.lineTo(p2.x, p2.y - 6 * z); ctx.stroke();
  }
});
P('paperSheets', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.5);
  ctx.fillStyle = '#e8e4d4';
  for (let i = 0; i < 3; i++) ctx.fillRect(p.x - 6 * z + i * 4.5 * z, p.y - 9 * z, 4 * z, 6 * z);
});
P('press', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.65);
  ctx.fillStyle = '#6b5433';
  ctx.fillRect(p.x - 5 * z, p.y - 14 * z, 10 * z, 2.4 * z);
  ctx.fillRect(p.x - 1.4 * z, p.y - 14 * z, 2.8 * z, 10 * z);
  ctx.fillRect(p.x - 6 * z, p.y - 4 * z, 12 * z, 3 * z);
});
P('flasks', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  const cols = ['#6ac0a0', '#c06ab0', '#c0b06a'];
  for (let i = 0; i < 3; i++) {
    ctx.fillStyle = cols[i];
    ctx.beginPath();
    ctx.moveTo(p.x - 6 * z + i * 5 * z, p.y - 3 * z);
    ctx.lineTo(p.x - 4 * z + i * 5 * z, p.y - 9 * z);
    ctx.lineTo(p.x - 2 * z + i * 5 * z, p.y - 3 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('herbBundle', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.3);
  ctx.strokeStyle = '#6aa844'; ctx.lineWidth = 1.4 * z;
  for (let i = 0; i < 4; i++) {
    ctx.beginPath();
    ctx.moveTo(p.x, p.y - 12 * z);
    ctx.lineTo(p.x - 3 * z + i * 2 * z, p.y - 4 * z);
    ctx.stroke();
  }
});
P('coinPress', (ctx, g, a, z) => {
  ctx.fillStyle = '#7a6a58';
  ctx.fillRect(a.x - 6 * z, a.y - 4 * z, 12 * z, 4 * z);
  ctx.fillRect(a.x - 2 * z, a.y - 14 * z, 4 * z, 10 * z);
});
P('coinStack', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  ctx.fillStyle = '#e8c14a';
  for (let i = 0; i < 4; i++) {
    ctx.beginPath();
    ctx.ellipse(p.x, p.y - 2 * z - i * 1.8 * z, 4.2 * z, 1.8 * z, 0, 0, Math.PI * 2);
    ctx.fill();
  }
});
P('gemDisplay', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.5);
  ctx.fillStyle = '#f0d070';
  ctx.beginPath();
  ctx.moveTo(p.x, p.y - 14 * z);
  ctx.lineTo(p.x + 4 * z, p.y - 9 * z);
  ctx.lineTo(p.x, p.y - 4 * z);
  ctx.lineTo(p.x - 4 * z, p.y - 9 * z);
  ctx.closePath(); ctx.fill();
});
P('ingots', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.55);
  ctx.fillStyle = '#9aa0aa';
  for (let i = 0; i < 3; i++) ctx.fillRect(p.x - 7 * z + i * 5 * z, p.y - 4 * z, 4.2 * z, 3 * z);
});
P('goldGlint', (ctx, g, a, z, col, b) => {
  const p = mid(g.bottom, g.right, 0.5);
  const t = (G.time * 0.8 + b.id) % 1;
  ctx.fillStyle = '#f0c040';
  ctx.beginPath(); ctx.arc(p.x, p.y - 4 * z, 3 * z, 0, Math.PI * 2); ctx.fill();
  ctx.globalAlpha = 0.5 * (1 - t);
  ctx.fillStyle = '#fff6c0';
  ctx.beginPath(); ctx.arc(p.x, p.y - 4 * z, 3 * z + t * 7 * z, 0, Math.PI * 2); ctx.fill();
  ctx.globalAlpha = 1;
});
P('glassPanes', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.45);
  ctx.fillStyle = 'rgba(159,208,216,0.8)';
  for (let i = 0; i < 3; i++) ctx.fillRect(p.x - 7 * z + i * 5 * z, p.y - 10 * z, 4 * z, 8 * z);
});
P('pots', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.4);
  ctx.fillStyle = '#a4614a';
  for (let i = 0; i < 3; i++) {
    ctx.beginPath();
    ctx.ellipse(p.x - 6 * z + i * 6 * z, p.y - 3 * z, 2.8 * z, 3.4 * z, 0, 0, Math.PI * 2);
    ctx.fill();
  }
});
P('brickStacks', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.35);
  ctx.fillStyle = '#b4553c';
  for (let r = 0; r < 3; r++) {
    for (let c = 0; c < 3; c++) {
      ctx.fillRect(p.x - 8 * z + c * 5.5 * z, p.y - 3 * z - r * 2.6 * z, 4.6 * z, 2.2 * z);
    }
  }
});
P('vats', (ctx, g, a, z) => {
  for (let i = 0; i < 3; i++) {
    const p = mid(g.left, g.bottom, 0.25 + i * 0.25);
    ctx.fillStyle = '#5a4530';
    ctx.beginPath(); ctx.ellipse(p.x, p.y - 3 * z, 5 * z, 3 * z, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#6a4a2a';
    ctx.beginPath(); ctx.ellipse(p.x, p.y - 4 * z, 3.6 * z, 2 * z, 0, 0, Math.PI * 2); ctx.fill();
  }
});
P('barrels', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.35);
  for (let i = 0; i < 3; i++) {
    const x = p.x - 8 * z + i * 7 * z, y = p.y - 3 * z;
    ctx.fillStyle = '#8a5f33';
    ctx.beginPath(); ctx.ellipse(x, y, 3.4 * z, 5 * z, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#4a3826'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x - 3.4 * z, y); ctx.lineTo(x + 3.4 * z, y); ctx.stroke();
  }
});
P('kettle', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.35);
  ctx.fillStyle = '#7a6a58';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 7 * z, 6 * z, 5 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = '#3a3028';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 10 * z, 5 * z, 2 * z, 0, 0, Math.PI * 2); ctx.fill();
});
P('ovenMouth', (ctx, g, a, z, col, b) => {
  const p = mid(g.left, g.bottom, 0.5);
  ctx.fillStyle = '#8a6a4a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 6 * z, 9 * z, 8 * z, 0, Math.PI, 0); ctx.fill();
  ctx.fillStyle = busy(b) ? '#ff9a3a' : '#2a1e14';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 4 * z, 4 * z, 3 * z, 0, Math.PI, 0); ctx.fill();
});
P('breadRack', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  ctx.fillStyle = '#c89a52';
  for (let i = 0; i < 3; i++) {
    ctx.beginPath();
    ctx.ellipse(p.x - 5 * z + i * 5 * z, p.y - 5 * z, 2.4 * z, 1.8 * z, 0, 0, Math.PI * 2);
    ctx.fill();
  }
});
P('meatHooks', (ctx, g, a, z) => {
  const p1 = mid(g.bottom, g.right, 0.25), p2 = mid(g.bottom, g.right, 0.75);
  ctx.strokeStyle = '#6a6a72'; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(p1.x, p1.y - 14 * z); ctx.lineTo(p2.x, p2.y - 14 * z); ctx.stroke();
  ctx.fillStyle = '#b0524a';
  for (let i = 0; i < 2; i++) {
    const p = mid(p1, p2, 0.3 + i * 0.4);
    ctx.beginPath(); ctx.ellipse(p.x, p.y - 9 * z, 2.6 * z, 4 * z, 0, 0, Math.PI * 2); ctx.fill();
  }
});
P('block', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.3);
  ctx.fillStyle = '#7a5a35';
  ctx.fillRect(p.x - 4 * z, p.y - 6 * z, 8 * z, 6 * z);
});
P('saltPans', (ctx, g, a, z) => {
  for (let i = 0; i < 4; i++) {
    const p = mid(g.left, g.bottom, 0.2 + (i % 2) * 0.4);
    const q = mid(p, g.right, i < 2 ? 0.18 : 0.45);
    ctx.fillStyle = 'rgba(210,225,235,0.75)';
    ctx.beginPath(); ctx.ellipse(q.x, q.y - 1 * z, 7 * z, 4 * z, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#9a9080'; ctx.lineWidth = 1; ctx.stroke();
  }
});
P('saltHeap', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  ctx.fillStyle = '#e6e6ee';
  ctx.beginPath();
  ctx.moveTo(p.x - 6 * z, p.y);
  ctx.lineTo(p.x, p.y - 8 * z);
  ctx.lineTo(p.x + 6 * z, p.y);
  ctx.closePath(); ctx.fill();
});
P('charMound', (ctx, g, a, z) => {
  ctx.fillStyle = '#3c3a38';
  ctx.beginPath(); ctx.ellipse(g.cx, g.cy - 6 * z, 13 * z, 11 * z, 0, Math.PI, 0); ctx.fill();
  ctx.fillStyle = '#5a5450';
  ctx.beginPath(); ctx.ellipse(g.cx, g.cy - 6 * z, 13 * z, 3.4 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 1.2;
  for (let i = 0; i < 5; i++) {
    ctx.beginPath();
    ctx.moveTo(g.cx - 10 * z + i * 5 * z, g.cy - 6 * z);
    ctx.lineTo(g.cx - 6 * z + i * 3 * z, g.cy - 16 * z);
    ctx.stroke();
  }
});

// ===========================================================================
// Extraction
// ===========================================================================
P('headFrame', (ctx, g, a, z, col, b) => {
  const x = g.cx, y = g.cy - 2 * z;
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2.4 * z;
  ctx.beginPath();
  ctx.moveTo(x - 9 * z, y); ctx.lineTo(x - 3 * z, y - 26 * z);
  ctx.moveTo(x + 9 * z, y); ctx.lineTo(x + 3 * z, y - 26 * z);
  ctx.moveTo(x - 3 * z, y - 26 * z); ctx.lineTo(x + 3 * z, y - 26 * z);
  ctx.stroke();
  const spin = busy(b) ? G.time * 1.6 + b.id : b.id;
  ctx.strokeStyle = '#4a4e56'; ctx.lineWidth = 1.6 * z;
  ctx.beginPath(); ctx.arc(x, y - 26 * z, 4 * z, 0, Math.PI * 2); ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x, y - 26 * z);
  ctx.lineTo(x + Math.cos(spin) * 4 * z, y - 26 * z + Math.sin(spin) * 4 * z);
  ctx.stroke();
  ctx.strokeStyle = '#3a3028'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(x, y - 22 * z); ctx.lineTo(x, y - 6 * z); ctx.stroke();
});
P('oreCart', (ctx, g, a, z, col, b) => {
  const p = mid(g.bottom, g.right, 0.35);
  const roll = busy(b) ? Math.sin(G.time * 0.9 + b.id) * 5 * z : 0;
  ctx.fillStyle = '#5a4a3a';
  ctx.fillRect(p.x - 5 * z + roll, p.y - 7 * z, 10 * z, 5 * z);
  ctx.fillStyle = '#3a3028';
  ctx.beginPath();
  ctx.arc(p.x - 3 * z + roll, p.y - 1 * z, 1.8 * z, 0, Math.PI * 2);
  ctx.arc(p.x + 3 * z + roll, p.y - 1 * z, 1.8 * z, 0, Math.PI * 2);
  ctx.fill();
});
P('coalHeap', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.35);
  ctx.fillStyle = '#2e2c2a';
  ctx.beginPath();
  ctx.moveTo(p.x - 7 * z, p.y); ctx.lineTo(p.x, p.y - 8 * z);
  ctx.lineTo(p.x + 7 * z, p.y); ctx.closePath(); ctx.fill();
});
P('oreHeap', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.35);
  ctx.fillStyle = '#8b6f5e';
  ctx.beginPath();
  ctx.moveTo(p.x - 7 * z, p.y); ctx.lineTo(p.x, p.y - 8 * z);
  ctx.lineTo(p.x + 7 * z, p.y); ctx.closePath(); ctx.fill();
});
P('clayHeap', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  ctx.fillStyle = '#b06a4a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 3 * z, 8 * z, 4 * z, 0, Math.PI, 0); ctx.fill();
});
P('sandHeap', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  ctx.fillStyle = '#d8c48a';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 3 * z, 8 * z, 4 * z, 0, Math.PI, 0); ctx.fill();
});
P('peatStacks', (ctx, g, a, z) => {
  ctx.fillStyle = '#4a3a2a';
  for (let i = 0; i < 3; i++) {
    const p = mid(g.left, g.bottom, 0.25 + i * 0.25);
    for (let k = 0; k < 3; k++) ctx.fillRect(p.x - 3 * z, p.y - 2 * z - k * 2.2 * z, 6 * z, 1.8 * z);
  }
});
P('pit', (ctx, g, a, z) => {
  ctx.fillStyle = 'rgba(40,28,18,0.6)';
  ctx.beginPath(); ctx.ellipse(g.cx, g.cy + 1 * z, g.halfW * 0.5, g.halfH * 0.5, 0, 0, Math.PI * 2); ctx.fill();
});
P('rubble', (ctx, g, a, z) => {
  ctx.fillStyle = '#b6b6c2';
  for (let i = 0; i < 6; i++) {
    const p = mid(g.left, g.right, 0.15 + (i % 3) * 0.3);
    const q = mid(p, g.bottom, i < 3 ? 0.2 : 0.55);
    ctx.beginPath();
    ctx.moveTo(q.x - 3 * z, q.y);
    ctx.lineTo(q.x, q.y - 4 * z);
    ctx.lineTo(q.x + 3 * z, q.y);
    ctx.closePath(); ctx.fill();
  }
});
P('pickaxe', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.55);
  ctx.strokeStyle = '#8a6a44'; ctx.lineWidth = 1.8 * z;
  ctx.beginPath(); ctx.moveTo(p.x, p.y - 1 * z); ctx.lineTo(p.x + 4 * z, p.y - 13 * z); ctx.stroke();
  ctx.strokeStyle = '#9aa0aa'; ctx.lineWidth = 2 * z;
  ctx.beginPath(); ctx.moveTo(p.x, p.y - 14 * z); ctx.lineTo(p.x + 8 * z, p.y - 12 * z); ctx.stroke();
});
P('crane', (ctx, g, a, z, col, b) => {
  const x = g.left.x + 8 * z, y = g.left.y - 2 * z;
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 2.6 * z;
  ctx.beginPath();
  ctx.moveTo(x, y); ctx.lineTo(x, y - 30 * z);
  ctx.lineTo(x + 20 * z, y - 24 * z);
  ctx.stroke();
  const swing = busy(b) ? Math.sin(G.time * 0.7 + b.id) * 3 * z : 0;
  ctx.strokeStyle = '#4a3826'; ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x + 20 * z, y - 24 * z);
  ctx.lineTo(x + 20 * z + swing, y - 12 * z);
  ctx.stroke();
  ctx.fillStyle = '#8a6a44';
  ctx.fillRect(x + 17 * z + swing, y - 12 * z, 6 * z, 5 * z);
});
P('logs', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.3);
  ctx.fillStyle = '#8a5f33';
  for (let r = 0; r < 2; r++) {
    for (let c = 0; c < 3 - r; c++) {
      const x = p.x - 7 * z + c * 5.5 * z + r * 2.8 * z, y = p.y - 2.5 * z - r * 4.4 * z;
      ctx.beginPath(); ctx.ellipse(x, y, 2.6 * z, 2.4 * z, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#a3703a';
      ctx.beginPath(); ctx.ellipse(x, y, 1.3 * z, 1.2 * z, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#8a5f33';
    }
  }
});
P('plankStack', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.4);
  ctx.fillStyle = '#c09a5e';
  for (let i = 0; i < 4; i++) ctx.fillRect(p.x - 8 * z, p.y - 2 * z - i * 2.2 * z, 16 * z, 1.8 * z);
});
P('axeBlock', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.55);
  ctx.fillStyle = '#6b4a2c';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 4 * z, 4 * z, 4.5 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#8a6a44'; ctx.lineWidth = 1.6 * z;
  ctx.beginPath(); ctx.moveTo(p.x, p.y - 8 * z); ctx.lineTo(p.x + 5 * z, p.y - 16 * z); ctx.stroke();
  ctx.fillStyle = '#c0c6d0';
  ctx.beginPath();
  ctx.moveTo(p.x + 4 * z, p.y - 15 * z);
  ctx.lineTo(p.x + 9 * z, p.y - 18 * z);
  ctx.lineTo(p.x + 8 * z, p.y - 13 * z);
  ctx.closePath(); ctx.fill();
});
P('sawHorse', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.7);
  ctx.strokeStyle = '#7a5a35'; ctx.lineWidth = 1.6 * z;
  ctx.beginPath();
  ctx.moveTo(p.x - 4 * z, p.y); ctx.lineTo(p.x, p.y - 7 * z);
  ctx.lineTo(p.x + 4 * z, p.y);
  ctx.moveTo(p.x - 5 * z, p.y - 7 * z); ctx.lineTo(p.x + 5 * z, p.y - 7 * z);
  ctx.stroke();
});

// ===========================================================================
// Farms and pens
// ===========================================================================
function fieldSpots(g, n, fn) {
  for (let i = 0; i < n; i++) {
    const u2 = 0.18 + (i % 4) * 0.22;
    const v2 = 0.2 + Math.floor(i / 4) * 0.28;
    const p = mid(mid(g.left, g.top, u2), mid(g.bottom, g.right, u2), v2);
    fn(p, i);
  }
}
P('cropWheat', (ctx, g, a, z, col, b) => {
  ctx.strokeStyle = '#d9b845'; ctx.lineWidth = 1.4 * z;
  fieldSpots(g, 12, (p, i) => {
    const sway = Math.sin(G.time * 1.1 + i + b.id) * 1.2 * z;
    ctx.beginPath();
    ctx.moveTo(p.x, p.y);
    ctx.lineTo(p.x + sway, p.y - 7 * z);
    ctx.stroke();
  });
});
P('cropVines', (ctx, g, a, z) => {
  ctx.strokeStyle = '#6b5433'; ctx.lineWidth = 1.6 * z;
  fieldSpots(g, 8, (p) => {
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x, p.y - 8 * z); ctx.stroke();
  });
  ctx.fillStyle = '#7a4a8a';
  fieldSpots(g, 8, (p) => {
    ctx.beginPath(); ctx.arc(p.x + 1.5 * z, p.y - 5 * z, 2 * z, 0, Math.PI * 2); ctx.fill();
  });
});
P('cropPoles', (ctx, g, a, z) => {
  ctx.strokeStyle = '#8a7049'; ctx.lineWidth = 1.6 * z;
  fieldSpots(g, 8, (p) => {
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x, p.y - 13 * z); ctx.stroke();
  });
  ctx.strokeStyle = '#8aa84a'; ctx.lineWidth = 2.4 * z;
  fieldSpots(g, 8, (p) => {
    ctx.beginPath(); ctx.moveTo(p.x, p.y - 3 * z); ctx.lineTo(p.x, p.y - 11 * z); ctx.stroke();
  });
});
P('cropHerbs', (ctx, g, a, z) => {
  ctx.fillStyle = '#6aa844';
  fieldSpots(g, 12, (p) => {
    ctx.beginPath(); ctx.arc(p.x, p.y - 2 * z, 2.6 * z, 0, Math.PI * 2); ctx.fill();
  });
});
P('cropFlax', (ctx, g, a, z, col, b) => {
  ctx.strokeStyle = '#b8c86a'; ctx.lineWidth = 1.2 * z;
  fieldSpots(g, 12, (p, i) => {
    const sway = Math.sin(G.time * 1.3 + i + b.id) * 1 * z;
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x + sway, p.y - 6 * z); ctx.stroke();
  });
  ctx.fillStyle = '#8aa8d8';
  fieldSpots(g, 12, (p) => {
    ctx.beginPath(); ctx.arc(p.x, p.y - 6 * z, 1.2 * z, 0, Math.PI * 2); ctx.fill();
  });
});
P('cropTrees', (ctx, g, a, z) => {
  fieldSpots(g, 6, (p) => {
    ctx.fillStyle = '#5a4127';
    ctx.fillRect(p.x - 1 * z, p.y - 6 * z, 2 * z, 6 * z);
    ctx.fillStyle = '#3a7034';
    ctx.beginPath(); ctx.arc(p.x, p.y - 9 * z, 5 * z, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#c05a52';
    ctx.beginPath(); ctx.arc(p.x + 2 * z, p.y - 10 * z, 1.2 * z, 0, Math.PI * 2); ctx.fill();
  });
});
P('pen', (ctx, g, a, z) => {
  ctx.strokeStyle = '#8a7049'; ctx.lineWidth = 1.8 * z;
  ctx.beginPath();
  ctx.moveTo(g.top.x, g.top.y - 4 * z);
  ctx.lineTo(g.right.x, g.right.y - 4 * z);
  ctx.lineTo(g.bottom.x, g.bottom.y - 4 * z);
  ctx.lineTo(g.left.x, g.left.y - 4 * z);
  ctx.closePath(); ctx.stroke();
});
P('sheep', (ctx, g, a, z, col, b) => {
  fieldSpots(g, 4, (p, i) => {
    const wob = Math.sin(G.time * 0.6 + i * 2 + b.id) * 2 * z;
    ctx.fillStyle = '#efe9dd';
    ctx.beginPath(); ctx.ellipse(p.x + wob, p.y - 4 * z, 4.5 * z, 3 * z, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#4a4238';
    ctx.beginPath(); ctx.arc(p.x + wob + 4 * z, p.y - 6 * z, 1.6 * z, 0, Math.PI * 2); ctx.fill();
  });
});
P('cow', (ctx, g, a, z, col, b) => {
  fieldSpots(g, 3, (p, i) => {
    const wob = Math.sin(G.time * 0.5 + i * 2 + b.id) * 2 * z;
    ctx.fillStyle = '#e8e2d4';
    ctx.beginPath(); ctx.ellipse(p.x + wob, p.y - 5 * z, 6 * z, 3.6 * z, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#6b4a2c';
    ctx.beginPath(); ctx.ellipse(p.x + wob - 2 * z, p.y - 6 * z, 2.4 * z, 1.8 * z, 0, 0, Math.PI * 2); ctx.fill();
    ctx.beginPath(); ctx.arc(p.x + wob + 6 * z, p.y - 7 * z, 2 * z, 0, Math.PI * 2); ctx.fill();
  });
});
P('fieldHut', (ctx, g, a, z) => {
  const p = mid(g.left, g.top, 0.16);
  ctx.fillStyle = '#8a7049';
  ctx.fillRect(p.x - 4 * z, p.y - 9 * z, 8 * z, 9 * z);
  ctx.fillStyle = '#9a7a3e';
  ctx.beginPath();
  ctx.moveTo(p.x - 6 * z, p.y - 9 * z);
  ctx.lineTo(p.x, p.y - 16 * z);
  ctx.lineTo(p.x + 6 * z, p.y - 9 * z);
  ctx.closePath(); ctx.fill();
});
P('paddock', (ctx, g, a, z) => {
  ctx.strokeStyle = '#8a7049'; ctx.lineWidth = 1.6 * z;
  const p1 = mid(g.bottom, g.right, 0.1), p2 = mid(g.bottom, g.right, 0.9);
  ctx.beginPath(); ctx.moveTo(p1.x, p1.y - 6 * z); ctx.lineTo(p2.x, p2.y - 6 * z); ctx.stroke();
  for (let i = 0; i <= 4; i++) {
    const p = mid(p1, p2, i / 4);
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(p.x, p.y - 9 * z); ctx.stroke();
  }
});
P('hay', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.left, 0.3);
  ctx.fillStyle = '#d9b845';
  ctx.beginPath(); ctx.ellipse(p.x, p.y - 4 * z, 5 * z, 4.5 * z, 0, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#b8964a'; ctx.lineWidth = 1;
  ctx.beginPath(); ctx.arc(p.x, p.y - 4 * z, 3 * z, 0, Math.PI * 2); ctx.stroke();
});
P('horseShoe', (ctx, g, a, z) => {
  ctx.strokeStyle = '#8a92a0'; ctx.lineWidth = 2 * z;
  ctx.beginPath(); ctx.arc(a.x, a.y - 7 * z, 4 * z, Math.PI * 0.15, Math.PI * 0.85, true); ctx.stroke();
});
P('antlers', (ctx, g, a, z) => {
  ctx.strokeStyle = '#c8b088'; ctx.lineWidth = 1.6 * z;
  for (const s of [-1, 1]) {
    ctx.beginPath();
    ctx.moveTo(a.x, a.y - 2 * z);
    ctx.lineTo(a.x + s * 6 * z, a.y - 10 * z);
    ctx.moveTo(a.x + s * 3 * z, a.y - 6 * z);
    ctx.lineTo(a.x + s * 8 * z, a.y - 6 * z);
    ctx.stroke();
  }
});
P('hideRack', (ctx, g, a, z) => {
  const p1 = mid(g.bottom, g.right, 0.2), p2 = mid(g.bottom, g.right, 0.8);
  ctx.strokeStyle = '#7a5a35'; ctx.lineWidth = 1.4 * z;
  ctx.beginPath(); ctx.moveTo(p1.x, p1.y - 13 * z); ctx.lineTo(p2.x, p2.y - 13 * z); ctx.stroke();
  ctx.fillStyle = '#9a7448';
  for (let i = 0; i < 2; i++) {
    const p = mid(p1, p2, 0.3 + i * 0.4);
    ctx.beginPath();
    ctx.moveTo(p.x - 4 * z, p.y - 13 * z);
    ctx.lineTo(p.x + 4 * z, p.y - 13 * z);
    ctx.lineTo(p.x + 3 * z, p.y - 4 * z);
    ctx.lineTo(p.x - 3 * z, p.y - 4 * z);
    ctx.closePath(); ctx.fill();
  }
});
P('baskets', (ctx, g, a, z) => {
  const p = mid(g.bottom, g.right, 0.35);
  ctx.fillStyle = '#b8a06a';
  for (let i = 0; i < 2; i++) {
    ctx.beginPath();
    ctx.ellipse(p.x - 4 * z + i * 8 * z, p.y - 3 * z, 3.4 * z, 3 * z, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#c03a4a';
    ctx.beginPath(); ctx.arc(p.x - 4 * z + i * 8 * z, p.y - 5 * z, 1.4 * z, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#b8a06a';
  }
});
P('fishRack', (ctx, g, a, z) => {
  const p1 = mid(g.bottom, g.right, 0.2), p2 = mid(g.bottom, g.right, 0.8);
  ctx.strokeStyle = '#7a5a35'; ctx.lineWidth = 1.4 * z;
  ctx.beginPath(); ctx.moveTo(p1.x, p1.y - 12 * z); ctx.lineTo(p2.x, p2.y - 12 * z); ctx.stroke();
  ctx.fillStyle = '#8aa8b8';
  for (let i = 0; i < 4; i++) {
    const p = mid(p1, p2, 0.15 + i * 0.24);
    ctx.beginPath();
    ctx.ellipse(p.x, p.y - 8 * z, 1.6 * z, 4 * z, 0, 0, Math.PI * 2);
    ctx.fill();
  }
});
P('net', (ctx, g, a, z) => {
  const p = mid(g.left, g.bottom, 0.3);
  ctx.strokeStyle = 'rgba(200,190,160,0.85)'; ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    ctx.beginPath();
    ctx.moveTo(p.x - 6 * z + i * 3 * z, p.y - 12 * z);
    ctx.lineTo(p.x - 3 * z + i * 3 * z, p.y - 1 * z);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(p.x - 6 * z, p.y - 12 * z + i * 2.8 * z);
    ctx.lineTo(p.x + 6 * z, p.y - 12 * z + i * 2.8 * z);
    ctx.stroke();
  }
});

// ===========================================================================
// Harbour
// ===========================================================================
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

// ===========================================================================
// Military
// ===========================================================================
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
