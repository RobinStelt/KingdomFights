// ---------------------------------------------------------------------------
// render_props_farm.js - farms and pens: crops swaying in the field grid,
// fences, grazing livestock silhouettes and the fisher's rack and net.
// ---------------------------------------------------------------------------
'use strict';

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
