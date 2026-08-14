// ---------------------------------------------------------------------------
// render_occlusion.js - occlusion silhouettes.
//
// A unit standing behind a building is drawn first and then painted over, so
// it simply vanishes. Everything that a building hides gets a silhouette in
// the owner's colour drawn on top, the way the original does it -- otherwise
// you lose villagers behind your own town centre.
// ---------------------------------------------------------------------------
'use strict';

function buildingScreenPoly(b) {
  const look = lookFor(b.type);
  const info = Sprites.manifest && Sprites.manifest[b.type];
  const prog = b.complete ? 1 : Math.max(0.12, b.buildProgress);
  // the sprite records its own apex; fall back to the catalogue height
  const h = (info ? info.apex : look.h + 26) * Cam.zoom * prog;

  // A building does not fill its tiles. The models inset the walls to about
  // four fifths of the footprint and let the roof overhang a little, so using
  // the bare footprint outlines villagers who are standing beside the house in
  // plain view. These two factors track what the models actually do.
  // These are the model's own numbers, not guesses: tools/blender_buildings.py
  // insets the walls to 0.78 of the tile footprint and oversails the roof by
  // a tenth of that.
  const cx = b.x + b.w / 2, cy = b.y + b.h / 2;
  const corner = (fx, fy, k) => toScreen(cx + (fx - cx) * k, cy + (fy - cy) * k);
  const WALL = 0.78, ROOF = 0.86;
  const t = corner(b.x, b.y, WALL);
  const r = corner(b.x + b.w, b.y, WALL);
  const bo = corner(b.x + b.w, b.y + b.h, WALL);
  const l = corner(b.x, b.y + b.h, WALL);
  const tR = corner(b.x, b.y, ROOF);
  const rR = corner(b.x + b.w, b.y, ROOF);
  const lR = corner(b.x, b.y + b.h, ROOF);

  // The silhouette of a house on a diamond footprint. The roof is pitched, so
  // the eaves at the side corners sit well below the ridge; a flat lid at
  // ridge height reaches out over open sky and outlines whoever walks there.
  // and the wall top likewise: the models raise the catalogue height by 1.40,
  // which is where the eaves sit. Taking a fixed fraction of the ridge height
  // instead put the eaves half a storey too high on anything long and low.
  const eave = Math.min(h, look.h * 1.40 * Cam.zoom * prog);
  const pts = [[lR.x, lR.y - eave], [tR.x, tR.y - h], [rR.x, rR.y - eave],
               [r.x, r.y], [bo.x, bo.y], [l.x, l.y]];
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  for (const q of pts) {
    x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]);
    y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]);
  }
  return { pts, x0, x1, y0, y1, depth: b.x + b.y + (b.w + b.h) * 0.5 };
}

function drawOccludedUnits(ctx) {
  const z = Cam.zoom;
  const boxes = [];
  for (const b of G.buildings) {
    if (b.dead || b.def.walkable) continue;          // farms hide nothing
    if (!G.revealAll && !G.viewFog.isExplored(Math.floor(b.cx), Math.floor(b.cy))) continue;
    boxes.push(buildingScreenPoly(b));
  }
  if (!boxes.length) return;

  for (const u of G.units) {
    if (u.dead) continue;
    if (u.act === 'work') continue;    // inside the building, nothing to outline
    if (u.owner !== G.humanId && !G.revealAll && !G.viewFog.isVisible(Math.floor(u.x), Math.floor(u.y))) continue;
    const p = toScreen(u.x, u.y);
    // sized off the sheet where there is one: a frigate is nothing like a
    // villager, and a fixed man-sized box would miss most of it
    const probe = unitCell(u, p, z, Math.cos(u.facing) >= 0 ? 1 : -1,
                           u.type === 'villager' && !u.act && u.order.type === 'idle');
    const ux0 = probe ? probe.x : p.x - 14 * z;
    const ux1 = probe ? probe.x + probe.w : p.x + 14 * z;
    const uy0 = probe ? probe.y : p.y - 30 * z;
    const uy1 = probe ? probe.y + probe.h : p.y + 2 * z;
    const depth = u.x + u.y;

    const over = [];
    for (const bx of boxes) {
      if (bx.depth <= depth) continue;               // drawn before the unit
      if (bx.x1 < ux0 || bx.x0 > ux1 || bx.y1 < uy0 || bx.y0 > uy1) continue;
      over.push(bx);
    }
    if (!over.length) continue;

    const color = G.players[u.owner].color;
    ctx.save();
    // Clip to the buildings in front, so only the part of him that is really
    // behind one is outlined. His legs sticking out below the wall keep the
    // sprite they already have.
    ctx.beginPath();
    for (const bx of over) {
      ctx.moveTo(bx.pts[0][0], bx.pts[0][1]);
      for (let i = 1; i < bx.pts.length; i++) ctx.lineTo(bx.pts[i][0], bx.pts[i][1]);
      ctx.closePath();
    }
    ctx.clip();

    const isVill = u.type === 'villager';
    const resting = isVill && !u.act && u.order.type === 'idle';
    const dx = Math.cos(u.facing) >= 0 ? 1 : -1;
    const cell = unitCell(u, p, z, dx, resting);
    const ring = cell && outlineSheet(cell.key, shade(color, 55));
    if (ring) {
      // the figure's own outline, from the sheet -- no filled body behind it
      ctx.drawImage(ring, cell.sx, cell.sy, cell.sw, cell.sh,
                    cell.x, cell.y, cell.w, cell.h);
    } else {
      // units without a sheet get a stroked stand-in, still hollow
      ctx.strokeStyle = shade(color, 55);
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(p.x - 4 * z, p.y - 2 * z);
      ctx.lineTo(p.x + 4 * z, p.y - 2 * z);
      ctx.lineTo(p.x + 3 * z, p.y - 17 * z);
      ctx.lineTo(p.x - 3 * z, p.y - 17 * z);
      ctx.closePath();
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(p.x, p.y - 20.5 * z, 3.2 * z, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();

    if (G.selection.has('u' + u.id)) {
      ctx.strokeStyle = '#e8f5c8';
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, 11 * z, 5.5 * z, 0, 0, Math.PI * 2);
      ctx.stroke();
    }
  }
}
