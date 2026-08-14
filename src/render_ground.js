// ---------------------------------------------------------------------------
// render_ground.js - terrain fill, roads, fog of war and the water sparkle.
//
// One fill per terrain, as before -- a sprite per tile would be ten thousand
// drawImage calls a frame -- but the fill is now a pattern rendered in
// Blender instead of a flat colour. tools/blender_ground.py makes each image
// periodic over the screen lattice, so `repeat` really does tile.
// ---------------------------------------------------------------------------
'use strict';

const TERRAIN_COLORS = ['#4a7133', '#537a38', '#7b6a45', '#27567f', '#cbb883'];
const TERRAIN_EDGE  = ['#43682e', '#4b7033', '#6f5f3d', '#1f4a70', '#b8a674'];

const Ground = { meta: null, base: 'assets/ground/', img: {}, pat: {} };

function loadGroundTextures(base) {
  base = base || 'assets/ground/';
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      Ground.meta = m;
      Ground.base = base;
      (m.terrains || m.names.map((n) => ({ name: n, frames: 1 }))).forEach((t, i) => {
        Ground.img[i] = [];
        for (let f = 0; f < (t.frames || 1); f++) {
          const img = new Image();
          img.src = assetUrl(base, 'terrain_' + t.name
            + (t.frames > 1 ? '_' + String(f).padStart(2, '0') : ''));
          Ground.img[i].push(img);
        }
        Ground.img[i].period = t.period || 0;
      });
    })
    .catch(() => {});
}

// The pattern is anchored on iso (0,0), which is exactly where the camera
// transform puts it, so the texture stays welded to the grid while scrolling.
// Water has eight frames that carry its crests forward by one spacing, so the
// sea moves without the fill ever leaving the lattice.
function terrainFill(ctx, t) {
  const set = Ground.img[t];
  if (!set || !set.length) return TERRAIN_COLORS[t];
  const idx = set.length > 1 && set.period
    ? Math.floor(((G.time / set.period) % 1 + 1) % 1 * set.length) % set.length : 0;
  const img = set[idx];
  if (!img || !img.complete || !img.naturalWidth) return TERRAIN_COLORS[t];
  try {
    const key = t + ':' + idx;
    let pat = Ground.pat[key];
    if (!pat) { pat = ctx.createPattern(img, 'repeat'); Ground.pat[key] = pat; }
    if (!pat || !pat.setTransform || typeof DOMMatrix !== 'function') return pat || TERRAIN_COLORS[t];
    const isoC = U.worldToIso(Cam.wx, Cam.wy);
    const k = Cam.zoom / (Ground.meta.ss || 1);
    pat.setTransform(new DOMMatrix()
      .translateSelf(-isoC.x * Cam.zoom + G.canvas.width / 2,
                     -isoC.y * Cam.zoom + G.canvas.height / 2)
      .scaleSelf(k, k));
    return pat;
  } catch (e) { return TERRAIN_COLORS[t]; }
}

function drawTerrain(ctx, b) {
  const hw = (U.TILE_W / 2) * Cam.zoom;
  const hh = (U.TILE_H / 2) * Cam.zoom;
  const paths = [];
  for (let i = 0; i < TERRAIN_COLORS.length; i++) paths.push(null);

  const fog = G.viewFog;
  for (let y = b.y0; y <= b.y1; y++) {
    for (let x = b.x0; x <= b.x1; x++) {
      const i = y * G.world.w + x;
      if (fog && !fog.explored[i]) continue;
      const t = G.world.terrain[i];
      if (!paths[t]) paths[t] = new Path2D();
      const p = toScreen(x + 0.5, y + 0.5);
      const pp = paths[t];
      pp.moveTo(p.x, p.y - hh);
      pp.lineTo(p.x + hw, p.y);
      pp.lineTo(p.x, p.y + hh);
      pp.lineTo(p.x - hw, p.y);
      pp.closePath();
    }
  }
  for (let t = 0; t < paths.length; t++) {
    if (!paths[t]) continue;
    ctx.fillStyle = terrainFill(ctx, t);
    ctx.fill(paths[t]);
    if (Cam.zoom > 0.7) {
      ctx.strokeStyle = TERRAIN_EDGE[t];
      ctx.lineWidth = 1;
      ctx.stroke(paths[t]);
    }
  }
}

// ---------------------------------------------------------------------------
// A little movement on the water so the sea does not read as flat paint.
function drawWaterSparkle(ctx, b) {
  const z = Cam.zoom;
  if (z < 0.6) return;
  const w = G.world, fog = G.viewFog;
  ctx.strokeStyle = 'rgba(190,225,245,0.20)';
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  for (let y = b.y0; y <= b.y1; y++) {
    for (let x = b.x0; x <= b.x1; x++) {
      const i = y * w.w + x;
      if (w.terrain[i] !== TERRAIN.WATER) continue;
      if (fog && !fog.explored[i] && !G.revealAll) continue;
      const phase = ((x * 7 + y * 13) % 10) / 10;
      const t = (G.time * 0.35 + phase) % 1;
      const p = toScreen(x + 0.5, y + 0.5);
      const dx = (t - 0.5) * 16 * z;
      ctx.moveTo(p.x - 7 * z + dx, p.y + (phase - 0.5) * 8 * z);
      ctx.lineTo(p.x + 1 * z + dx, p.y + (phase - 0.5) * 8 * z);
    }
  }
  ctx.stroke();
}

// Roads are tiles, drawn as a flat ribbon on top of the terrain.
function drawRoads(ctx, b) {
  const w = G.world, fog = G.viewFog, z = Cam.zoom;
  const hw = (U.TILE_W / 2) * z + 0.5, hh = (U.TILE_H / 2) * z + 0.5;
  const dirt = new Path2D(), paved = new Path2D(), bridge = new Path2D();
  let any = false;
  for (let y = b.y0; y <= b.y1; y++) {
    for (let x = b.x0; x <= b.x1; x++) {
      const i = y * w.w + x;
      const r = w.road[i];
      if (!r) continue;
      if (fog && !fog.explored[i] && !G.revealAll) continue;
      any = true;
      const p = toScreen(x + 0.5, y + 0.5);
      const path = r === 2 ? paved : r === 3 ? bridge : dirt;
      path.moveTo(p.x, p.y - hh);
      path.lineTo(p.x + hw, p.y);
      path.lineTo(p.x, p.y + hh);
      path.lineTo(p.x - hw, p.y);
      path.closePath();
    }
  }
  if (!any) return;
  ctx.fillStyle = '#8a7550'; ctx.fill(dirt);
  ctx.fillStyle = '#9a9aa4'; ctx.fill(paved);
  ctx.fillStyle = '#8a6a44'; ctx.fill(bridge);
  if (z > 0.8) {
    ctx.strokeStyle = 'rgba(0,0,0,0.18)'; ctx.lineWidth = 1;
    ctx.stroke(dirt); ctx.stroke(paved); ctx.stroke(bridge);
  }
}

// ---------------------------------------------------------------------------
function drawFog(ctx, b) {
  const fog = G.viewFog;
  if (!fog || G.revealAll) return;
  const hw = (U.TILE_W / 2) * Cam.zoom + 0.6;
  const hh = (U.TILE_H / 2) * Cam.zoom + 0.6;
  const unexplored = new Path2D();
  const shroud = new Path2D();
  for (let y = b.y0; y <= b.y1; y++) {
    for (let x = b.x0; x <= b.x1; x++) {
      const i = y * G.world.w + x;
      const e = fog.explored[i], v = fog.visible[i];
      if (e && v) continue;
      const p = toScreen(x + 0.5, y + 0.5);
      const path = e ? shroud : unexplored;
      path.moveTo(p.x, p.y - hh);
      path.lineTo(p.x + hw, p.y);
      path.lineTo(p.x, p.y + hh);
      path.lineTo(p.x - hw, p.y);
      path.closePath();
    }
  }
  ctx.fillStyle = 'rgba(0,0,0,0.45)';
  ctx.fill(shroud);
  ctx.fillStyle = 'rgba(0,0,0,0.93)';
  ctx.fill(unexplored);
}
