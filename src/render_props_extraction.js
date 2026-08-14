// ---------------------------------------------------------------------------
// render_props_extraction.js - quarries, mines and lumberyards: head frames,
// ore carts, spoil heaps, cranes and the raw-material piles they produce.
// ---------------------------------------------------------------------------
'use strict';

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
