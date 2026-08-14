// ---------------------------------------------------------------------------
// render_scene.js - the main render() entry point: clears the canvas, draws
// terrain, depth-sorts nodes/buildings/units into one list and draws each in
// turn, then layers the effects, ghosts and fog on top.
// ---------------------------------------------------------------------------
'use strict';

function render(dt) {
  const ctx = G.ctx;
  const cv = G.canvas;
  ctx.fillStyle = '#141a12';
  ctx.fillRect(0, 0, cv.width, cv.height);

  const b = visibleTileBounds();
  drawTerrain(ctx, b);
  drawWaterSparkle(ctx, b);
  drawRoads(ctx, b);

  // collect drawables in the visible band, sort by depth
  const list = G.drawList;
  list.length = 0;
  const fog = G.viewFog;
  const seen = (x, y) => G.revealAll || fog.isVisible(Math.floor(x), Math.floor(y));
  const explored = (x, y) => G.revealAll || fog.isExplored(Math.floor(x), Math.floor(y));

  for (const n of G.nodes) {
    if (n.dead) continue;
    if (n.x < b.x0 - 2 || n.x > b.x1 + 2 || n.y < b.y0 - 2 || n.y > b.y1 + 2) continue;
    const isAnimal = isAnimalNode(n.type);
    if (isAnimal ? !seen(n.x, n.y) : !explored(n.x, n.y)) continue;
    list.push({ d: n.x + n.y, e: n, t: 0 });
  }
  for (const bl of G.buildings) {
    if (bl.dead) continue;
    if (bl.x + bl.w < b.x0 - 2 || bl.x > b.x1 + 2 || bl.y + bl.h < b.y0 - 2 || bl.y > b.y1 + 2) continue;
    if (!explored(bl.cx, bl.cy)) continue;
    list.push({ d: bl.x + bl.y + (bl.w + bl.h) * 0.5 - 0.01, e: bl, t: 1 });
  }
  for (const u of G.units) {
    if (u.dead) continue;
    // A worker who has reached his post is inside the building, not standing
    // next to it -- `u.act` only becomes 'work' once the walk there is done
    // (see the 'work' case in updateUnit), so this is exactly "arrived".
    if (u.act === 'work') continue;
    if (u.x < b.x0 - 2 || u.x > b.x1 + 2 || u.y < b.y0 - 2 || u.y > b.y1 + 2) continue;
    if (u.owner !== G.humanId && !seen(u.x, u.y)) continue;
    list.push({ d: u.x + u.y, e: u, t: 2 });
  }
  list.sort((a, c) => a.d - c.d);

  for (const it of list) {
    // One entity must never cost the whole frame. Everything drawn after a
    // throw is simply missing, which on screen looks like a map with a lone
    // villager on it and no buildings -- an hour of hunting the wrong bug.
    // The first failure per kind is reported once, then it is skipped.
    try {
      drawEntity(ctx, it);
    } catch (err) {
      const k = it.t + ':' + (it.e && it.e.type);
      if (!DrawFail[k]) {
        DrawFail[k] = String((err && err.message) || err);
        if (typeof console !== 'undefined') console.error('Zeichenfehler', k, err);
      }
    }
  }
  drawRest(ctx, b, dt);
  drawFailNotice(ctx);
}

// What went wrong, once per kind of entity. Shown in the corner so a broken
// sprite is visible instead of silently eating the map.
const DrawFail = {};

function drawFailNotice(ctx) {
  const keys = Object.keys(DrawFail);
  if (!keys.length) return;
  ctx.save();
  ctx.font = '12px monospace';
  ctx.fillStyle = 'rgba(140,20,20,0.85)';
  ctx.fillRect(8, 8, 8 + ctx.measureText(keys[0] + ': ' + DrawFail[keys[0]]).width, 18 * keys.length + 8);
  ctx.fillStyle = '#ffe';
  keys.forEach((k, i) => ctx.fillText(k + ': ' + DrawFail[k], 12, 24 + i * 18));
  ctx.restore();
}

function drawEntity(ctx, it) {
  {
    if (it.t === 0) {
      const n = it.e;
      const p = toScreen(n.x + 0.5, n.y + 0.5);
      const kind = n.type === 'tree' && (n.id & 3) === 0 ? 'treeleaf' : n.type;
      if (drawProp(ctx, n, p, Cam.zoom, kind)) { /* rendered */ }
      else if (n.type === 'tree') drawTree(ctx, n, p, Cam.zoom);
      else if (n.type === 'berry') drawBerry(ctx, p, Cam.zoom);
      else if (DEPOSIT_STYLE[n.type]) drawDeposit(ctx, n, p, Cam.zoom);
      else drawAnimal(ctx, n, p, Cam.zoom, n.type);
      if (G.selection.has('n' + n.id)) {
        ctx.strokeStyle = '#e8f5c8'; ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.ellipse(p.x, p.y, 14 * Cam.zoom, 7 * Cam.zoom, 0, 0, Math.PI * 2); ctx.stroke();
      }
    } else if (it.t === 1) {
      drawBuilding(ctx, it.e);
      if (G.selection.has('b' + it.e.id)) drawBuildingSelection(ctx, it.e);
    } else {
      drawUnit(ctx, it.e);
    }
  }
}

function drawRest(ctx, b, dt) {
  drawOccludedUnits(ctx);
  drawProjectiles(ctx);
  drawEffects(ctx, dt);
  drawPlacementGhost(ctx);
  drawFog(ctx, b);
  drawSelectionBox(ctx);

  // rally point of a selected building
  for (const key of G.selection) {
    if (typeof key === 'string' && key[0] === 'b') {
      const bb = G.buildingById.get(parseInt(key.slice(1), 10));
      if (bb && bb.rally) {
        const p = toScreen(bb.rally.x, bb.rally.y);
        ctx.strokeStyle = '#ffe9a0'; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.arc(p.x, p.y, 7, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(p.x, p.y - 7); ctx.lineTo(p.x, p.y - 20); ctx.stroke();
      }
    }
  }
}
