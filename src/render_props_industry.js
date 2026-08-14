// ---------------------------------------------------------------------------
// render_props_industry.js - workshop fittings: mills, kilns, furnaces, the
// anvil's swing, looms, presses and the goods they turn out.
// ---------------------------------------------------------------------------
'use strict';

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
