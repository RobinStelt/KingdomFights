// ---------------------------------------------------------------------------
// render_minimap.js - the minimap in the bottom-left panel.
// ---------------------------------------------------------------------------
'use strict';

function renderMinimap() {
  const c = G.minimap, ctx = G.mmCtx;
  const W = c.width, H = c.height;
  ctx.clearRect(0, 0, W, H);
  const sx = W / G.world.w, sy = H / G.world.h;
  const fog = G.viewFog;

  // terrain: cached bitmap of explored tiles, repainted every few frames
  const img = G.mmImage;
  const data = img.data;
  for (let y = 0; y < G.world.h; y++) {
    for (let x = 0; x < G.world.w; x++) {
      const i = y * G.world.w + x;
      const o = i * 4;
      let r, g, bl;
      if (!G.revealAll && !fog.explored[i]) { r = 12; g = 14; bl = 12; }
      else {
        const t = G.world.terrain[i];
        if (t === 3) { r = 47; g = 95; bl = 143; }
        else if (t === 2) { r = 123; g = 106; bl = 69; }
        else { r = 74; g = 113; bl = 51; }
        const nid = G.world.nodeAt[i];
        if (nid >= 0 && !G.nodes[nid].dead) {
          const nt = G.nodes[nid].type;
          if (nt === 'tree') { r = 32; g = 74; bl = 34; }
          else if (nt === 'gold') { r = 220; g = 180; bl = 60; }
          else if (nt === 'stone') { r = 170; g = 170; bl = 180; }
        }
        if (!G.revealAll && !fog.visible[i]) { r = (r * 0.62) | 0; g = (g * 0.62) | 0; bl = (bl * 0.62) | 0; }
      }
      data[o] = r; data[o + 1] = g; data[o + 2] = bl; data[o + 3] = 255;
    }
  }
  G.mmBuffer.getContext('2d').putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(G.mmBuffer, 0, 0, W, H);

  // entities
  for (const b of G.buildings) {
    if (b.dead) continue;
    if (!G.revealAll && !fog.isExplored(Math.floor(b.cx), Math.floor(b.cy))) continue;
    ctx.fillStyle = G.players[b.owner].color;
    ctx.fillRect(b.x * sx, b.y * sy, Math.max(2, b.w * sx), Math.max(2, b.h * sy));
  }
  for (const u of G.units) {
    if (u.dead) continue;
    if (u.owner !== G.humanId && !G.revealAll && !fog.isVisible(Math.floor(u.x), Math.floor(u.y))) continue;
    ctx.fillStyle = G.players[u.owner].color;
    ctx.fillRect(u.x * sx - 1, u.y * sy - 1, 2.5, 2.5);
  }

  // viewport rectangle
  const c0 = toWorld(0, 0), c1 = toWorld(G.canvas.width, 0);
  const c2 = toWorld(G.canvas.width, G.canvas.height), c3 = toWorld(0, G.canvas.height);
  ctx.strokeStyle = 'rgba(255,255,255,0.85)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(c0.x * sx, c0.y * sy);
  ctx.lineTo(c1.x * sx, c1.y * sy);
  ctx.lineTo(c2.x * sx, c2.y * sy);
  ctx.lineTo(c3.x * sx, c3.y * sy);
  ctx.closePath();
  ctx.stroke();
}
