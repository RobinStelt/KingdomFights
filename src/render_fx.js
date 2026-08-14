// ---------------------------------------------------------------------------
// render_fx.js - transient effects (floating text, hits, explosions,
// projectiles) and the interactive overlays: placement/road ghosts, the drag
// selection box and a building's selection outline.
// ---------------------------------------------------------------------------
'use strict';

function drawEffects(ctx, dt) {
  const z = Cam.zoom;
  for (let i = G.effects.length - 1; i >= 0; i--) {
    const e = G.effects[i];
    e.life -= dt;
    if (e.life <= 0) { G.effects.splice(i, 1); continue; }
    const p = toScreen(e.x, e.y);
    const a = e.life / e.maxLife;
    ctx.globalAlpha = a;
    if (e.type === 'float') {
      ctx.fillStyle = e.color;
      ctx.font = `bold ${Math.round(12 * z)}px system-ui, sans-serif`;
      ctx.textAlign = 'center';
      ctx.fillText(e.text, p.x, p.y - 34 * z - (1 - a) * 18);
    } else if (e.type === 'hit') {
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(p.x, p.y - 10 * z, (1 - a) * 10 * z + 2, 0, Math.PI * 2);
      ctx.stroke();
    } else if (e.type === 'boom') {
      ctx.fillStyle = e.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y - 6 * z, (1 - a) * 26 * z + 4, 0, Math.PI * 2);
      ctx.fill();
    } else if (e.type === 'corpse') {
      ctx.fillStyle = e.color;
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, 8 * z, 4 * z, 0, 0, Math.PI * 2);
      ctx.fill();
    } else if (e.type === 'rubble') {
      ctx.fillStyle = '#4a4a4a';
      for (let k = 0; k < 6; k++) {
        ctx.fillRect(p.x + Math.cos(k * 2.1) * 16 * z, p.y + Math.sin(k * 2.1) * 8 * z, 7 * z, 5 * z);
      }
    }
    ctx.globalAlpha = 1;
  }
}

function drawProjectiles(ctx) {
  const z = Cam.zoom;
  ctx.strokeStyle = '#f6f0d8';
  ctx.lineWidth = 1.6;
  for (const pr of G.projectiles) {
    if (pr.t < 0) continue;
    const k = U.clamp(pr.t / pr.total, 0, 1);
    const x = U.lerp(pr.x, pr.tx, k);
    const y = U.lerp(pr.y, pr.ty, k) - Math.sin(k * Math.PI) * 1.2;
    const p = toScreen(x, y);
    if (pr.splash > 0) {
      ctx.fillStyle = '#7a6a55';
      ctx.beginPath(); ctx.arc(p.x, p.y - 12 * z, 4 * z, 0, Math.PI * 2); ctx.fill();
    } else {
      const a = Math.atan2(pr.ty - pr.y, pr.tx - pr.x);
      ctx.beginPath();
      ctx.moveTo(p.x, p.y - 12 * z);
      ctx.lineTo(p.x - Math.cos(a) * 8 * z, p.y - 12 * z - Math.sin(a) * 4 * z);
      ctx.stroke();
    }
  }
}

// ---------------------------------------------------------------------------
// While dragging a road, show the exact tiles that will be paved.
function drawRoadGhost(ctx, def) {
  const t = G.hoverTile;
  if (!t) return;
  const z = Cam.zoom;
  const hw = (U.TILE_W / 2) * z, hh = (U.TILE_H / 2) * z;
  const from = G.roadDrag || { x0: Math.floor(t.x), y0: Math.floor(t.y) };
  const pts = linePoints(from.x0, from.y0, Math.floor(t.x), Math.floor(t.y));
  const w = G.world;
  ctx.lineWidth = 1.5;
  for (const pt of pts) {
    if (!w.inBounds(pt.x, pt.y)) continue;
    const k = w.i(pt.x, pt.y);
    const water = w.terrain[k] === TERRAIN.WATER;
    const ok = (def.roadTool === 3 ? water : !water) && !w.blocked[k]
      && w.buildingAt[k] < 0 && w.nodeAt[k] < 0;
    const p = toScreen(pt.x + 0.5, pt.y + 0.5);
    ctx.beginPath();
    ctx.moveTo(p.x, p.y - hh); ctx.lineTo(p.x + hw, p.y);
    ctx.lineTo(p.x, p.y + hh); ctx.lineTo(p.x - hw, p.y);
    ctx.closePath();
    ctx.fillStyle = ok ? 'rgba(160,150,110,0.55)' : 'rgba(230,70,70,0.35)';
    ctx.fill();
    ctx.strokeStyle = ok ? '#d8cba0' : '#ff6b6b';
    ctx.stroke();
  }
  G.placeValid = false;
}

function drawPlacementGhost(ctx) {
  const pl = G.placing;
  if (!pl) return;
  const def = BUILDINGS[pl.type];
  const t = G.hoverTile;
  if (!t) return;
  const x = Math.floor(t.x - (def.w - 1) / 2);
  const y = Math.floor(t.y - (def.h - 1) / 2);
  if (pl.road) { drawRoadGhost(ctx, def); return; }
  const ok = G.world.canPlace(x, y, def.w, def.h, def)
    && G.viewFog.isExplored(x, y) && siteOkAt(pl.type, x, y);
  const a = toScreen(x, y), b = toScreen(x + def.w, y);
  const c = toScreen(x + def.w, y + def.h), d = toScreen(x, y + def.h);
  ctx.beginPath();
  ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.lineTo(c.x, c.y); ctx.lineTo(d.x, d.y);
  ctx.closePath();
  ctx.fillStyle = ok ? 'rgba(90,220,110,0.35)' : 'rgba(230,70,70,0.35)';
  ctx.fill();
  ctx.strokeStyle = ok ? '#7ef08e' : '#ff6b6b';
  ctx.lineWidth = 2;
  ctx.stroke();
  G.placeValid = ok;
  G.placeTile = { x, y };
}

function drawSelectionBox(ctx) {
  const s = G.dragSelect;
  if (!s) return;
  const x = Math.min(s.x0, s.x1), y = Math.min(s.y0, s.y1);
  const w = Math.abs(s.x1 - s.x0), h = Math.abs(s.y1 - s.y0);
  ctx.strokeStyle = '#d6e9a0';
  ctx.lineWidth = 1.5;
  ctx.setLineDash([5, 4]);
  ctx.strokeRect(x, y, w, h);
  ctx.setLineDash([]);
  ctx.fillStyle = 'rgba(214,233,160,0.10)';
  ctx.fillRect(x, y, w, h);
}

function drawBuildingSelection(ctx, b) {
  const top = toScreen(b.x, b.y), right = toScreen(b.x + b.w, b.y);
  const bottom = toScreen(b.x + b.w, b.y + b.h), left = toScreen(b.x, b.y + b.h);
  ctx.strokeStyle = '#e8f5c8';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(top.x, top.y); ctx.lineTo(right.x, right.y);
  ctx.lineTo(bottom.x, bottom.y); ctx.lineTo(left.x, left.y);
  ctx.closePath();
  ctx.stroke();
}
