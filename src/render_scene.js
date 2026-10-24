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
  drawVillageSquares(ctx, b);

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
    // The village square stands apart from the hall it belongs to, so each
    // of its pieces takes its own place in the queue -- at the fire's or the
    // bench's own depth, not the building's, or people sitting in front of
    // the fire would be drawn behind the flames.
    if (bl.type === 'towncenter' && bl.complete) {
      const pieces = squarePieces(bl);
      if (pieces) for (const it of pieces) list.push({ d: it.x + it.y, e: it, t: 3 });
    }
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

// Which prop sheet a tree node draws with. A forest reads as generated if
// every tree is the same species, so the mix is weighted rather than even --
// spruce (the 'tree' fallback, still what an unrendered species falls back
// to) and the plain broadleaf dominate, the researched species are scattered
// through at lower weight. Later batches (ash, dead snag, felled tree) just
// push another {kind, w} entry here.
const TREE_SPECIES = [
  { kind: 'tree', w: 4 },      // spruce
  { kind: 'treeleaf', w: 3 },  // generic broadleaf
  { kind: 'birch', w: 2 },
  { kind: 'pine', w: 2 },
  { kind: 'oak', w: 1 },
  { kind: 'beech', w: 2 },
  { kind: 'maple', w: 1 },
  { kind: 'poplar', w: 1 },
  { kind: 'willow', w: 1 },
  { kind: 'snag', w: 1 },      // dead standing -- an accent, never common
];
const TREE_SPECIES_TOTAL = TREE_SPECIES.reduce((s, e) => s + e.w, 0);

function treeKind(id) {
  // stable per node id, never the clock, so a tree keeps its species
  let t = ((id * 2654435761) >>> 0) % TREE_SPECIES_TOTAL;
  for (const e of TREE_SPECIES) {
    if (t < e.w) return e.kind;
    t -= e.w;
  }
  return 'tree';
}

// Below this share of its wood, a tree stops being drawn as a tree: the crown
// comes down and the tile shows the 'felled' sheet -- a stump with whatever
// is left of the trunk beside it -- instead.
//
// Set high on purpose. A tree holds 120 wood and a villager takes 0.39 a
// second, so the first cutoff tried -- 0.55 -- meant 138 seconds of chopping
// plus six walks to the drop-off before anything on screen changed at all,
// and in a real game you simply never saw the tree come down. It is also the
// wrong way round physically: felling a tree is the quick part, and bucking
// and hauling the trunk away is what takes the rest of the afternoon. So the
// tree falls after roughly the first carry load and the four stages spread
// across everything after it, one step per ~27 wood.
const FELLED_AT = 0.90;

// Which column of the felled sheet a part-chopped tree is on. Unlike every
// other prop, that sheet's columns are ordered stages of the work rather than
// interchangeable variants, so the column is progress: 0 is the whole trunk
// lying by a fresh stump, the last is a bare stump and chips.
//
// A pure function of n.amount / n.maxAmount, never of the clock. n.amount is
// authoritative sim state -- world.js sets it, save.js serialises it and
// net.js hashes it -- so every client works out the same stage on the same
// frame, and a tree does not shuffle its picture while nobody is chopping it.
// Returns -1 while the tree is still standing.
function felledStage(n, cols) {
  const max = n.maxAmount || 1;
  const f = (n.amount || 0) / max;
  if (!(f < FELLED_AT)) return -1;
  const t = 1 - f / FELLED_AT;                 // 0 just under the cutoff, 1 empty
  const s = Math.floor(t * cols);
  return s < 0 ? 0 : (s >= cols ? cols - 1 : s);
}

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
      // Tiere stehen nicht zwingend in der Feldmitte -- ein Hase versetzt sich
      // in kleinen Haken innerhalb seines Feldes.
      const w = isAnimalNode(n.type) ? animalPos(n) : { x: n.x + 0.5, y: n.y + 0.5 };
      const p = toScreen(w.x, w.y);
      const species = n.type === 'tree' ? treeKind(n.id) : n.type;
      let kind = species;
      let col = -1;
      if (n.type === 'tree') {
        // propCols is 0 until the tree manifest has loaded, and 0 means
        // "leave the column alone" -- the tree simply stays standing for
        // those first frames rather than picking a stage out of thin air
        const cols = propCols('felled');
        const stage = cols ? felledStage(n, cols) : -1;
        if (stage >= 0) { kind = 'felled'; col = stage; }
      }
      if (drawProp(ctx, n, p, Cam.zoom, kind, col)) { /* rendered */ }
      // no felled sheet on disk: fall back to the standing species, and only
      // then to the hand-drawn tree. A chopped tile must never go blank.
      else if (kind !== species && drawProp(ctx, n, p, Cam.zoom, species)) { /* rendered */ }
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
    } else if (it.t === 3) {
      drawSquarePiece(ctx, it.e);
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
