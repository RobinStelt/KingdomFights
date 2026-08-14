// ---------------------------------------------------------------------------
// render.js - isometric renderer + minimap
// ---------------------------------------------------------------------------
'use strict';

const TERRAIN_COLORS = ['#4a7133', '#537a38', '#7b6a45', '#27567f', '#cbb883'];
const TERRAIN_EDGE  = ['#43682e', '#4b7033', '#6f5f3d', '#1f4a70', '#b8a674'];

// maxZoom geht ueber die 2.0 hinaus, bis zu der die Sheets bei ss:2 pixelgenau
// sind -- darueber skaliert der Browser hoch, was leicht weich wird, aber ein
// naeherer Blick auf Einheiten und Gebaeude ist das wert.
const Cam = { wx: 0, wy: 0, zoom: 1, minZoom: 0.45, maxZoom: 3.2 };

function toScreen(wx, wy) {
  const iso = U.worldToIso(wx, wy);
  const isoC = U.worldToIso(Cam.wx, Cam.wy);
  return {
    x: (iso.x - isoC.x) * Cam.zoom + G.canvas.width / 2,
    y: (iso.y - isoC.y) * Cam.zoom + G.canvas.height / 2,
  };
}

function toWorld(sx, sy) {
  const isoC = U.worldToIso(Cam.wx, Cam.wy);
  const ix = (sx - G.canvas.width / 2) / Cam.zoom + isoC.x;
  const iy = (sy - G.canvas.height / 2) / Cam.zoom + isoC.y;
  return U.isoToWorld(ix, iy);
}

function visibleTileBounds(pad) {
  pad = pad || 3;
  const c0 = toWorld(0, 0);
  const c1 = toWorld(G.canvas.width, 0);
  const c2 = toWorld(0, G.canvas.height);
  const c3 = toWorld(G.canvas.width, G.canvas.height);
  const xs = [c0.x, c1.x, c2.x, c3.x], ys = [c0.y, c1.y, c2.y, c3.y];
  return {
    x0: Math.max(0, Math.floor(Math.min.apply(null, xs)) - pad),
    x1: Math.min(G.world.w - 1, Math.ceil(Math.max.apply(null, xs)) + pad),
    y0: Math.max(0, Math.floor(Math.min.apply(null, ys)) - pad),
    y1: Math.min(G.world.h - 1, Math.ceil(Math.max.apply(null, ys)) + pad),
  };
}

function diamondPath(ctx, sx, sy, hw, hh) {
  ctx.moveTo(sx, sy - hh);
  ctx.lineTo(sx + hw, sy);
  ctx.lineTo(sx, sy + hh);
  ctx.lineTo(sx - hw, sy);
  ctx.closePath();
}

// ---------------------------------------------------------------------------
// ---------------------------------------------------------------------------
// Ground. One fill per terrain, as before -- a sprite per tile would be ten
// thousand drawImage calls a frame -- but the fill is now a pattern rendered
// in Blender instead of a flat colour. tools/blender_ground.py makes each
// image periodic over the screen lattice, so `repeat` really does tile.
// ---------------------------------------------------------------------------
// ---------------------------------------------------------------------------
// Asset URLs. build.js decides which format actually shipped -- WebP once
// tools/convert_webp.py has run, PNG otherwise -- and hands over a content
// hash per file. That hash in the query is what earns the `immutable` header:
// the browser may keep the file for good, and re-rendering one building
// expires that building alone instead of the other six hundred. Opened
// straight off disk there is no build and no window.ASSETS, so this falls
// back to the plain PNG path it always was.
// ---------------------------------------------------------------------------
function assetUrl(base, name) {
  const cfg = (typeof window === 'object' && window && window.ASSETS) || null;
  const url = base + name + ((cfg && cfg.ext) || '.png');
  const v = cfg && cfg.v && cfg.v[url];
  return v ? url + '?v=' + v : url;
}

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

// ---------------------------------------------------------------------------
function drawTree(ctx, n, p, z) {
  const s = z;
  ctx.fillStyle = 'rgba(0,0,0,0.22)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 2 * s, 13 * s, 6 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#5a4127';
  ctx.fillRect(p.x - 2 * s, p.y - 12 * s, 4 * s, 14 * s);
  const shade = (n.x * 7 + n.y * 13) % 3;
  ctx.fillStyle = ['#2f5d2a', '#356a2e', '#284f24'][shade];
  ctx.beginPath();
  ctx.moveTo(p.x, p.y - 40 * s);
  ctx.lineTo(p.x + 13 * s, p.y - 12 * s);
  ctx.lineTo(p.x - 13 * s, p.y - 12 * s);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = ['#3a7034', '#417d39', '#31612c'][shade];
  ctx.beginPath();
  ctx.moveTo(p.x, p.y - 50 * s);
  ctx.lineTo(p.x + 10 * s, p.y - 24 * s);
  ctx.lineTo(p.x - 10 * s, p.y - 24 * s);
  ctx.closePath();
  ctx.fill();
}

// ---------------------------------------------------------------------------
// Mineral deposits. Each one gets its own rock shape and mineral colour, so a
// clay pit never looks like a coal seam -- and certainly never like a sheep.
// ---------------------------------------------------------------------------
const DEPOSIT_STYLE = {
  stone:     { rock: ['#a8a8b4', '#8b8b98'], vein: '#d5d5de', grains: '#c4c4cf', form: 'boulder' },
  clay:      { rock: ['#a0603f', '#824c31'], vein: '#c07a52', grains: '#b06a4a', form: 'mound' },
  sand:      { rock: ['#d8c48a', '#bfa96f'], vein: '#efe0b0', grains: '#e8d4a0', form: 'mound' },
  coal:      { rock: ['#3f3c3a', '#2b2927'], vein: '#6a6560', grains: '#141312', form: 'boulder' },
  ironore:   { rock: ['#8b6f5e', '#6d5647'], vein: '#b5714a', grains: '#a35f3c', form: 'boulder' },
  copperore: { rock: ['#8a6b52', '#6d543f'], vein: '#4fae94', grains: '#63c4a8', form: 'boulder' },
  goldore:   { rock: ['#8a7a4a', '#6d5f38'], vein: '#f2cf4a', grains: '#ffe07a', form: 'boulder' },
};

function drawDeposit(ctx, n, p, z) {
  const st = DEPOSIT_STYLE[n.type];
  const s = z;
  // a stable per-node wobble so a cluster does not look stamped
  const seed = (n.x * 7 + n.y * 13) % 5;
  const w = 1 + (seed - 2) * 0.06;

  ctx.fillStyle = 'rgba(0,0,0,0.25)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 2 * s, 14 * s * w, 6.5 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  if (st.form === 'mound') {
    // a worked pit: heaped material with a scooped-out face
    ctx.fillStyle = st.rock[1];
    ctx.beginPath();
    ctx.ellipse(p.x, p.y - 2 * s, 14 * s * w, 7 * s, 0, Math.PI, 0);
    ctx.fill();
    ctx.fillStyle = st.rock[0];
    ctx.beginPath();
    ctx.moveTo(p.x - 13 * s * w, p.y - 2 * s);
    ctx.quadraticCurveTo(p.x - 4 * s, p.y - 15 * s, p.x + 6 * s, p.y - 9 * s);
    ctx.quadraticCurveTo(p.x + 12 * s, p.y - 6 * s, p.x + 13 * s * w, p.y - 2 * s);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = st.vein;
    ctx.beginPath();
    ctx.ellipse(p.x + 2 * s, p.y - 4 * s, 6 * s, 2.4 * s, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = st.grains;
    for (let i = 0; i < 5; i++) {
      ctx.beginPath();
      ctx.arc(p.x - 8 * s + i * 4 * s, p.y - 3 * s - (i % 2) * 3 * s, 1.3 * s, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    // an outcrop: two overlapping boulders with a visible seam
    ctx.fillStyle = st.rock[1];
    ctx.beginPath();
    ctx.moveTo(p.x - 14 * s * w, p.y);
    ctx.lineTo(p.x - 9 * s, p.y - 13 * s);
    ctx.lineTo(p.x - 1 * s, p.y - 16 * s);
    ctx.lineTo(p.x + 5 * s, p.y - 10 * s);
    ctx.lineTo(p.x + 12 * s * w, p.y - 2 * s);
    ctx.lineTo(p.x + 3 * s, p.y + 4 * s);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = st.rock[0];
    ctx.beginPath();
    ctx.moveTo(p.x - 9 * s, p.y - 13 * s);
    ctx.lineTo(p.x - 1 * s, p.y - 16 * s);
    ctx.lineTo(p.x + 5 * s, p.y - 10 * s);
    ctx.lineTo(p.x - 2 * s, p.y - 6 * s);
    ctx.closePath();
    ctx.fill();
    // a second, smaller rock in front
    ctx.fillStyle = st.rock[1];
    ctx.beginPath();
    ctx.moveTo(p.x + 4 * s, p.y + 2 * s);
    ctx.lineTo(p.x + 7 * s, p.y - 7 * s);
    ctx.lineTo(p.x + 13 * s, p.y - 5 * s);
    ctx.lineTo(p.x + 14 * s, p.y + 1 * s);
    ctx.closePath();
    ctx.fill();
    // the mineral itself, which is what tells the types apart
    ctx.fillStyle = st.vein;
    ctx.beginPath();
    ctx.moveTo(p.x - 7 * s, p.y - 8 * s);
    ctx.lineTo(p.x - 2 * s, p.y - 12 * s);
    ctx.lineTo(p.x + 1 * s, p.y - 8 * s);
    ctx.lineTo(p.x - 4 * s, p.y - 5 * s);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = st.grains;
    ctx.beginPath();
    ctx.arc(p.x - 4 * s, p.y - 9 * s, 1.8 * s, 0, Math.PI * 2);
    ctx.arc(p.x + 2 * s, p.y - 11 * s, 1.3 * s, 0, Math.PI * 2);
    ctx.arc(p.x + 9 * s, p.y - 3 * s, 1.2 * s, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawBerry(ctx, p, z) {
  const s = z;
  ctx.fillStyle = '#2f5d2a';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y - 6 * s, 12 * s, 9 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#d3435c';
  for (let i = 0; i < 5; i++) {
    const a = i * 1.3;
    ctx.beginPath();
    ctx.arc(p.x + Math.cos(a) * 6 * s, p.y - 6 * s + Math.sin(a) * 4 * s, 2 * s, 0, Math.PI * 2);
    ctx.fill();
  }
}

// ---------------------------------------------------------------------------
// Wildlife. Four legs, a real head and species-specific markings -- fleece and
// a stubby tail on sheep, tusks and bristles on boar, antlers and a dappled
// back on deer. They graze on the spot so the map is never quite still.
// ---------------------------------------------------------------------------
const ANIMAL_STYLE = {
  sheep: { body: '#eee8db', shade: '#d3cbba', head: '#4a4238', leg: '#4a4238',
           bw: 10, bh: 6.4, hx: 9, hy: -11, hr: 3.2 },
  boar:  { body: '#54443a', shade: '#3b2f28', head: '#3b2f28', leg: '#2b231e',
           bw: 11, bh: 6.8, hx: 10, hy: -9, hr: 3.6 },
  deer:  { body: '#a4703c', shade: '#8a5c2f', head: '#a4703c', leg: '#6b4a28',
           bw: 9.5, bh: 5.4, hx: 9, hy: -13, hr: 2.9 },
  // The hare is half the size of the rest and sits low, so the ears are the
  // only part of it that reads at tile size -- they get their own branch below.
  hare:  { body: '#9a7c56', shade: '#7a6142', head: '#9a7c56', leg: '#5f4a33',
           bw: 5.4, bh: 3.6, hx: 5, hy: -6.5, hr: 2.0 },
};

// Trees, bushes and ore. The columns of these sheets are variants, not
// frames: the variant comes from the node id so a tree keeps its shape, and
// the mirrored row doubles the number of looks for nothing.
function propCell(n, p, z, kind) {
  const set = UnitSprites.manifest && UnitSprites.manifest.prop;
  const info = set && set[kind];
  const base = info && sheetImage(info.sheet);
  if (!base || !base.complete || !base.naturalWidth) return null;
  const q = info.ss || 1;
  const col = (n.id * 7919) % info.cols;
  const row = (n.id >> 3) & 1;
  return {
    key: info.sheet, img: base,
    sx: col * info.cw * q, sy: row * info.ch * q,
    sw: info.cw * q, sh: info.ch * q,
    x: p.x - info.ax * z, y: p.y - info.ay * z,
    w: info.cw * z, h: info.ch * z,
  };
}

function drawProp(ctx, n, p, z, kind) {
  const c = propCell(n, p, z, kind);
  if (!c) return false;
  ctx.drawImage(c.img, c.sx, c.sy, c.sw, c.sh, c.x, c.y, c.w, c.h);
  return true;
}

function drawAnimal(ctx, n, p, z, kind) {
  const cell = beastCell(n, p, z, kind);
  if (cell) {                              // no team colour on livestock
    ctx.drawImage(cell.img, cell.sx, cell.sy, cell.sw, cell.sh,
                  cell.x, cell.y, cell.w, cell.h);
    return;
  }

  const st = ANIMAL_STYLE[kind] || ANIMAL_STYLE.deer;
  const s = z;
  const dir = ((n.x * 3 + n.y) % 2) ? 1 : -1;
  // grazing: the head dips on a slow, per-animal cycle
  const t = G.time * 0.7 + n.id * 1.7;
  const graze = Math.max(0, Math.sin(t)) * 4 * s;
  const step = Math.sin(t * 1.6) * 1.2 * s;

  ctx.fillStyle = 'rgba(0,0,0,0.24)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1.5 * s, st.bw * 1.05 * s, 4 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  const by = p.y - st.bh * s - 1 * s;

  // legs, front pair offset from back so they read as four
  ctx.strokeStyle = st.leg;
  ctx.lineWidth = 1.9 * s;
  ctx.lineCap = 'round';
  const legs = [[-0.62, step], [-0.38, -step], [0.42, -step], [0.66, step]];
  for (const [f, sw] of legs) {
    const lx = p.x + f * st.bw * s * dir;
    ctx.beginPath();
    ctx.moveTo(lx, by + st.bh * 0.5 * s);
    ctx.lineTo(lx + sw, p.y);
    ctx.stroke();
  }
  ctx.lineCap = 'butt';

  // body
  ctx.fillStyle = st.body;
  ctx.beginPath();
  ctx.ellipse(p.x, by, st.bw * s, st.bh * s, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = st.shade;
  ctx.beginPath();
  ctx.ellipse(p.x, by + st.bh * 0.42 * s, st.bw * 0.92 * s, st.bh * 0.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  if (kind === 'sheep') {
    ctx.fillStyle = st.body;
    for (let i = 0; i < 5; i++) {
      const a = -0.4 + i * 0.55;
      ctx.beginPath();
      ctx.arc(p.x + Math.cos(a) * st.bw * 0.66 * s,
              by - st.bh * 0.45 * s + Math.sin(a) * 1.6 * s, 3.4 * s, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (kind === 'boar') {
    ctx.strokeStyle = '#241d18';
    ctx.lineWidth = 1.3 * s;
    for (let i = 0; i < 5; i++) {
      const bx = p.x - st.bw * 0.5 * s + i * st.bw * 0.25 * s;
      ctx.beginPath();
      ctx.moveTo(bx, by - st.bh * 0.85 * s);
      ctx.lineTo(bx + 1 * s * dir, by - st.bh * 1.5 * s);
      ctx.stroke();
    }
  } else {
    ctx.fillStyle = 'rgba(245,232,205,0.75)';
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.arc(p.x - 4 * s + i * 3.4 * s, by - 1.6 * s - (i % 2) * 2.4 * s, 1.1 * s, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // neck and head
  const hx = p.x + st.hx * s * dir;
  const hy = by + st.hy * s + graze;
  ctx.strokeStyle = st.body;
  ctx.lineWidth = 4 * s;
  ctx.beginPath();
  ctx.moveTo(p.x + st.bw * 0.55 * s * dir, by - st.bh * 0.2 * s);
  ctx.lineTo(hx, hy + 2 * s);
  ctx.stroke();
  ctx.fillStyle = st.head;
  ctx.beginPath();
  ctx.ellipse(hx, hy, st.hr * 1.25 * s, st.hr * s, 0.3 * dir, 0, Math.PI * 2);
  ctx.fill();

  // muzzle
  ctx.fillStyle = kind === 'sheep' ? '#5a5148' : shade(st.head, -18);
  ctx.beginPath();
  ctx.ellipse(hx + st.hr * 0.95 * s * dir, hy + 1 * s, 1.9 * s, 1.5 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // eye
  ctx.fillStyle = '#15100c';
  ctx.beginPath();
  ctx.arc(hx + st.hr * 0.25 * s * dir, hy - 0.8 * s, 0.7 * s, 0, Math.PI * 2);
  ctx.fill();

  if (kind === 'boar') {
    ctx.strokeStyle = '#e8e0cc';
    ctx.lineWidth = 1.5 * s;
    ctx.beginPath();
    ctx.moveTo(hx + st.hr * 0.8 * s * dir, hy + 1.6 * s);
    ctx.lineTo(hx + st.hr * 1.5 * s * dir, hy - 1.6 * s);
    ctx.stroke();
    ctx.fillStyle = st.head;                       // ear
    ctx.beginPath();
    ctx.moveTo(hx - 1 * s * dir, hy - 2.6 * s);
    ctx.lineTo(hx - 3 * s * dir, hy - 6 * s);
    ctx.lineTo(hx + 1 * s * dir, hy - 4 * s);
    ctx.closePath(); ctx.fill();
  } else if (kind === 'deer') {
    ctx.strokeStyle = '#b8935e';
    ctx.lineWidth = 1.5 * s;
    for (const side of [-1, 1]) {
      const ax = hx + side * 1.4 * s;
      ctx.beginPath();
      ctx.moveTo(ax, hy - 2 * s);
      ctx.lineTo(ax + side * 2.4 * s, hy - 8 * s);
      ctx.moveTo(ax + side * 1.2 * s, hy - 5 * s);
      ctx.lineTo(ax + side * 5 * s, hy - 6.5 * s);
      ctx.moveTo(ax + side * 2 * s, hy - 7 * s);
      ctx.lineTo(ax + side * 4.6 * s, hy - 10 * s);
      ctx.stroke();
    }
  } else if (kind === 'hare') {
    ctx.fillStyle = st.head;                       // the long upright ears
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.ellipse(hx - 0.6 * s * dir + side * 1.1 * s, hy - 4.2 * s,
                  1.0 * s, 3.4 * s, side * 0.22, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = '#3a2c1f';                     // dark tips
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.ellipse(hx - 0.6 * s * dir + side * 1.4 * s, hy - 6.9 * s,
                  0.7 * s, 1.1 * s, side * 0.22, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    ctx.fillStyle = st.head;                       // sheep ears
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.ellipse(hx - 0.5 * s * dir, hy - 1.5 * s + side * 2.2 * s, 2.1 * s, 1.1 * s,
                  side * 0.5, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // tail
  ctx.strokeStyle = st.shade;
  ctx.lineWidth = kind === 'deer' ? 1.6 * s : 2.4 * s;
  if (kind === 'hare') ctx.strokeStyle = '#e6dccb';   // the pale scut
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(p.x - st.bw * 0.9 * s * dir, by - st.bh * 0.3 * s);
  ctx.lineTo(p.x - st.bw * 1.15 * s * dir, by + (kind === 'deer' ? -3 : 1) * s);
  ctx.stroke();
  ctx.lineCap = 'butt';
}

// ---------------------------------------------------------------------------
function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  r = U.clamp(Math.round(r + amt), 0, 255);
  g = U.clamp(Math.round(g + amt), 0, 255);
  b = U.clamp(Math.round(b + amt), 0, 255);
  return `rgb(${r},${g},${b})`;
}

// Per-building look. With ~100 buildings, hand-authoring every silhouette is
// neither practical nor useful: the palette comes from the category, the
// proportions from the footprint, and a hash of the key varies roof pitch and
// tint so two neighbouring workshops never look stamped from the same mould.
// Landmarks that the eye needs to find instantly get an explicit override.
const CAT_STYLE = {
  infra:    { wall: ['#b5a68a', '#968873'], roof: '#8c6a3a' },
  housing:  { wall: ['#a58a5e', '#8a7049'], roof: '#a0603c' },
  food:     { wall: ['#b09a76', '#94805a'], roof: '#9a7238' },
  raw:      { wall: ['#8f7a58', '#75634a'], roof: '#6f5c44' },
  craft:    { wall: ['#8a8079', '#6e6660'], roof: '#5f5346' },
  water:    { wall: ['#9fa6ac', '#828a90'], roof: '#3f6a80' },
  culture:  { wall: ['#c2b79c', '#a49a82'], roof: '#7a5a86' },
  military: { wall: ['#a8a094', '#8a837a'], roof: '#7a4130' },
};
const STYLE_OVERRIDE = {
  towncenter:    { h: 40, roof: 26, flag: true },
  castle:        { h: 66, roof: 30, flag: true },
  fortress:      { h: 74, roof: 34, flag: true },
  cathedral:     { h: 78, roof: 40, flag: true },
  church:        { h: 46, roof: 34, flag: true },
  chapel:        { h: 34, roof: 26, flag: false },
  monument:      { h: 84, roof: 46, flag: true },
  lighthouse:    { h: 74, roof: 18, flag: false },
  watchtower:    { h: 56, roof: 20, flag: false },
  barbican:      { h: 62, roof: 22, flag: false },
  cannontower:   { h: 60, roof: 20, flag: false },
  outpost:       { h: 42, roof: 16, flag: false },
  harbor:        { h: 30, roof: 18, flag: true },
  shipyard:      { h: 32, roof: 20, flag: true },
  navalyard:     { h: 34, roof: 22, flag: true },
  university:    { h: 46, roof: 30, flag: true },
  market:        { h: 26, roof: 24, flag: true },
  hut:           { h: 16, roof: 18, flag: false },
  villa:         { h: 40, roof: 26, flag: true },
  stonewall:     { h: 30, roof: 4,  flag: false },
  palisade:      { h: 22, roof: 4,  flag: false },
  gate:          { h: 34, roof: 12, flag: false },
};

// Only what the still render cannot carry: smoke, steam and a glint. Sails,
// kilns, anvils and crops are modelled in 3D, and drawing the canvas version
// on top of them produced a giant white cross over the mill.
const LIVE_PROPS = ['smoke', 'steam', 'goldGlint'];

// Animated layers whose frames show a person actually doing the job (the
// miller hauling sacks, the smith at the anvil, ...) rather than a machine
// running on its own (sails in the wind, a bell, a portcullis). Named by the
// same layer names tools/blender_buildings.py's ANIM dict renders them under,
// which is why the list stays flat instead of per building. When a workshop
// has no one staffing it, these freeze on `drawBuildingSprite` -- an unstaffed
// mill still creaks in the wind, but no miller is there to haul sacks.
const PERSON_LAYERS = new Set([
  'miller', 'clerk', 'smith', 'sawyer', 'cutter', 'herbal', 'butcher',
  'mender', 'reaper', 'baker', 'trader', 'collier', 'digger', 'potter',
  'moulder', 'smelter', 'tanner', 'shepherd', 'visitor', 'grinder',
  'archer', 'drill',
]);

const _styleCache = {};
function styleFor(type) {
  let st = _styleCache[type];
  if (st) return st;
  const def = BUILDINGS[type] || {};
  const cat = CAT_STYLE[def.cat] || CAT_STYLE.infra;
  const ov = STYLE_OVERRIDE[type] || {};
  // stable hash of the key -> small deterministic variation
  let hsh = 0;
  for (let i = 0; i < type.length; i++) hsh = (hsh * 31 + type.charCodeAt(i)) & 0xffff;
  const foot = Math.max(def.w || 2, def.h || 2);
  const h = ov.h !== undefined ? ov.h : 14 + foot * 5 + (hsh % 7);
  const roof = ov.roof !== undefined ? ov.roof : 12 + foot * 3 + (hsh >> 3) % 6;
  const tint = ((hsh >> 6) % 5) - 2;
  const roofBase = shadeHex(cat.roof, tint * 6);
  st = {
    h, roof,
    wall: [shadeHex(cat.wall[0], tint * 4), shadeHex(cat.wall[1], tint * 4)],
    roofCol: [shade(roofBase, 18), shade(roofBase, -14), shade(roofBase, -34), shade(roofBase, 4)],
    flag: ov.flag !== undefined ? ov.flag : (def.trains || def.storage) ? true : false,
  };
  _styleCache[type] = st;
  return st;
}

// like shade(), but returns a hex string so it can be shaded again
function shadeHex(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  const r = U.clamp(((n >> 16) & 255) + amt, 0, 255);
  const g = U.clamp(((n >> 8) & 255) + amt, 0, 255);
  const b2 = U.clamp((n & 255) + amt, 0, 255);
  return '#' + ((1 << 24) + (r << 16) + (g << 8) + b2).toString(16).slice(1);
}

// ---------------------------------------------------------------------------
// Sprite atlas. Buildings are modelled in Blender and rendered to isometric
// PNGs by tools/blender_buildings.py; the canvas code below falls back to the
// procedural shapes whenever a sprite is missing, so the game still runs from
// a clean checkout before anything has been rendered.
// ---------------------------------------------------------------------------
const Sprites = { manifest: null, base: 'assets/buildings/', img: {},
                  ready: false, failed: {} };

function loadBuildingSprites(base) {
  base = base || 'assets/buildings/';
  // opening the file straight off disk has no fetch and no server; the
  // procedural renderer covers that case rather than throwing
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      // Only the manifest is fetched. Two hundred building images and their
      // animation frames come to a hundred and forty megabytes of decoded
      // bitmap, and pulling all of it in before the first frame is what left a
      // player looking at an empty map. Each is fetched when first drawn.
      Sprites.manifest = m;
      Sprites.base = base;
      Sprites.ready = true;
    })
    .catch(() => { Sprites.ready = false; });
}

// assets/buildings/<key>/body, and <key>/<layer>_NN beside it.
function buildingImage(key, name) {
  const path = key + '/' + (name || 'body');
  let img = Sprites.img[path];
  if (img === undefined) {
    if (typeof Image !== 'function') return null;
    img = new Image();
    img.src = assetUrl(Sprites.base, path);
    Sprites.img[path] = img;
  }
  return img;
}

// ---------------------------------------------------------------------------
// Villager sprite sheets. tools/blender_villager.py models the figure at human
// size, animates it and renders the whole cycle as one grid: columns are the
// frames of a stroke, rows are the two facings. A second sheet marks the parts
// that carry the player colour, so the same figure serves every player.
// ---------------------------------------------------------------------------
const UnitSprites = { manifest: null, base: 'assets/units/', img: {},
                      tint: {}, outline: {} };

// Lazily fetched, once, and remembered even while still decoding.
function sheetImage(name) {
  let img = UnitSprites.img[name];
  if (img === undefined) {
    if (typeof Image !== 'function') return null;
    img = new Image();
    img.src = assetUrl(UnitSprites.base, name);
    UnitSprites.img[name] = img;
  }
  return img;
}

function loadUnitSprites(base) {
  base = base || 'assets/units/';
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      UnitSprites.manifest = m;
      // Nothing is fetched here. There are close to three hundred sheets, and
      // eagerly decoding all of them cost a quarter of a gigabyte of bitmaps
      // before the first frame -- enough to wedge the tab. A sheet is loaded
      // the first time something actually needs it; until then the caller
      // falls back, which it already knew how to do.
      UnitSprites.base = base;
    })
    .catch(() => {});
}

// The colour mask filled with one player's colour, built once per colour. The
// alternative -- tinting every frame as it is drawn -- costs an offscreen pass
// per villager per frame, which is exactly the wrong place to spend it.
function teamTint(key, color) {
  const per = UnitSprites.tint[key] || (UnitSprites.tint[key] = {});
  if (key + color in per) return per[key + color];
  // Not until the source has actually decoded. Building from an Image that is
  // still in flight gives a 0x0 canvas, which drawImage refuses -- and since
  // the result was cached, that sheet stayed broken for the whole session.
  const src = sheetImage(key + '_team');
  if (!src || !src.complete || !src.naturalWidth) return null;
  let out = null;
  try {
    if (typeof document !== 'undefined') {
      const c = document.createElement('canvas');
      c.width = src.width; c.height = src.height;
      const g = c.getContext('2d');
      g.drawImage(src, 0, 0);
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = color;
      g.fillRect(0, 0, c.width, c.height);
      out = c;
    }
  } catch (e) { out = null; }               // no canvas in the headless tests
  per[key + color] = out;
  return out;
}

// Returns false when there is no sheet for this action, and the vector
// villager below takes over -- a fresh checkout has no renders yet.
function villagerMove(u, resting) {
  if (u.act) return u.act;                  // chop, mine, farm, forage, hunt, build
  if (u.path) return 'walk';
  return resting ? 'idle' : 'stand';
}

// Which cell of which sheet this villager is on, and where it goes on screen.
// Both the normal draw and the occlusion outline need exactly this, and they
// have to agree to the pixel or the outline slips off the figure.
// A soldier's sheet is chosen by his own type, not by the player's age: a
// militiaman exists from the Iron Age and a crossbowman from the Age of
// Chivalry, so each is already dressed for his own period.
//
// The attack phase comes out of `u.cooldown`, which the simulation already
// keeps: it is reset to the unit's rate on every blow and counts down to the
// next, so the stroke lands exactly when the damage does. No new state, and
// nothing that could drift between two clients.
function soldierCell(u, p, s, dx) {
  const m = UnitSprites.manifest;
  // a rider and his horse are one sheet: posing them apart on the canvas is
  // what made the old cavalry look like a man hovering over a pony
  const set = m && (u.def.cavalry ? m.cavalry
    : (u.def.ship || u.def.siege) ? m.machine : m.soldier);
  const per = set && set[u.type];
  if (!per) return null;
  const fighting = !u.path && u.order && /attack|flee/.test(u.order.type);
  let move = fighting ? 'attack' : (u.path ? 'walk' : 'stand');
  // a fishing boat has no attack sheet and a transport no reason to; anything
  // missing falls back rather than dropping the unit to its vector stand-in
  if (!per[move]) move = per.stand ? 'stand' : 'walk';
  const info = per[move];
  const base = info && sheetImage(info.sheet);
  if (!base || !base.complete || !base.naturalWidth) return null;
  let raw;
  if (move === 'attack') raw = 1 - (u.cooldown || 0) / Math.max(0.05, u.def.rate);
  else if (move === 'walk') raw = u.anim / (Math.PI * 2);
  else raw = G.time / info.period + u.id * 0.137;
  return cellOf(info, base, raw, p, s, facingRow(u, info));
}

// Which row of the sheet this unit faces. Two-row sheets are a side view and
// its mirror; four- and eight-row sheets are real world directions, which is
// what a horse needs -- seen head-on it is nothing like a flipped side view.
//
// Both are the same sum: the rows run anticlockwise from +x in equal steps, so
// the row is the facing rounded to the nearest step. Eight rows is the cavalry,
// where a quadrant of error made the horse walk sideways to its own body.
function facingRow(u, info) {
  const n = info.facings && info.facings.length;
  if (n === 4 || n === 8) {
    const q = Math.round(u.facing / (2 * Math.PI / n));
    return ((q % n) + n) % n;             // 0 = +x, then +y, -x, -y in turn
  }
  return Math.cos(u.facing) >= 0 ? 0 : 1;
}

function cellOf(info, base, raw, p, s, row) {
  const cyc = ((raw % 1) + 1) % 1;
  const col = Math.min(info.cols - 1, Math.floor(cyc * info.cols));
  const q = info.ss || 1;                 // the sheet is stored supersampled
  return {
    key: info.sheet, img: base,
    sx: col * info.cw * q, sy: Math.min(info.rows - 1, row) * info.ch * q,
    sw: info.cw * q, sh: info.ch * q,
    x: p.x - info.ax * s, y: p.y - info.ay * s,
    w: info.cw * s, h: info.ch * s,
  };
}

// Sheep, boar and deer. They are resource nodes, not units: they never turn,
// so the facing is fixed per node and the graze loop runs off the wall clock
// with the node's own offset, or a whole herd would chew in lockstep.
function beastCell(n, p, z, kind) {
  const set = UnitSprites.manifest && UnitSprites.manifest.beast;
  const per = set && set[kind];
  // Once anything has been taken off it, it has been hunted. `amount` is
  // simulation state the client already has, so no new flag is needed.
  const full = RESOURCE_NODES[n.type] && RESOURCE_NODES[n.type].amount;
  const hunted = full && n.amount < full - 0.01;
  // A hare that has just changed tile bounds across it rather than going on
  // cropping grass. The window is one turn of the hop cycle, so the leap plays
  // out once and hands back to the graze loop.
  const hopping = !hunted && per && per.hop && G.time < (n.hopUntil || 0);
  const info = per && ((hunted && per.dead) || (hopping && per.hop) || per.graze);
  const base = info && sheetImage(info.sheet);
  if (!base || !base.complete || !base.naturalWidth) return null;
  // The hop is phased off the moment it started, not off the shared clock, or
  // the leap would begin part-way through.
  const raw = hopping
    ? (G.time - (n.hopUntil - 0.6)) / info.period
    : G.time / info.period + n.id * 0.173;
  return cellOf(info, base, raw, p, z, n.id % Math.max(1, info.rows));
}

function villagerCell(u, p, s, dx, resting) {
  const byAge = UnitSprites.manifest && UnitSprites.manifest.villager;
  if (!byAge) return null;
  // The villager wears the age his owner has reached. A player who is not
  // there yet falls back to the newest wardrobe that exists.
  let set = null;
  for (let a = (G.players[u.owner].age | 0); a >= 0 && !set; a--) set = byAge[a];
  const move = villagerMove(u, resting);
  // No dedicated sheet for workshop labour yet -- the hammering "build" swing
  // reads as generic work until real per-job art exists (see todo_worker_ai.md).
  const info = (set && set[move]) || (move === 'work' && set && set.build);
  const key = info && info.sheet;
  const base = key && sheetImage(key);
  if (!base || !base.complete || !base.naturalWidth) return null;
  // u.anim advances only while the villager works or walks, so a stroke stops
  // the moment he does -- one swing is a full turn of that phase. Standing and
  // sitting leave it untouched, so those two breathe off the wall clock.
  const raw = info.clock === 'time'
    ? G.time / info.period + u.id * 0.137
    : u.anim / (Math.PI * 2);
  return cellOf(info, base, raw, p, s, facingRow(u, info));
}

function unitCell(u, p, s, dx, resting) {
  return u.type === 'villager'
    ? villagerCell(u, p, s, dx, resting)
    : soldierCell(u, p, s, dx);
}

function drawVillagerSprite(ctx, u, p, s, color, dx, resting) {
  const c = unitCell(u, p, s, dx, resting);
  if (!c) return false;
  ctx.drawImage(c.img, c.sx, c.sy, c.sw, c.sh, c.x, c.y, c.w, c.h);
  const tint = teamTint(c.key, color);
  if (tint) ctx.drawImage(tint, c.sx, c.sy, c.sw, c.sh, c.x, c.y, c.w, c.h);
  return true;
}

// An outline of the figure's own shape, in the player's colour: the sheet
// dilated by a pixel or two with the figure itself punched back out. Built
// once per sheet and colour, because doing it per frame would mean an
// offscreen pass per villager.
function outlineSheet(key, color) {
  const per = UnitSprites.outline[key] || (UnitSprites.outline[key] = {});
  if (color in per) return per[color];
  const src = sheetImage(key);
  if (!src || !src.complete || !src.naturalWidth) return null;   // see teamTint
  let out = null;
  try {
    if (typeof document !== 'undefined') {
      const w = src.width, h = src.height;
      const sil = document.createElement('canvas');
      sil.width = w; sil.height = h;
      const sg = sil.getContext('2d');
      sg.drawImage(src, 0, 0);
      sg.globalCompositeOperation = 'source-in';
      sg.fillStyle = color;
      sg.fillRect(0, 0, w, h);

      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      const g = c.getContext('2d');
      // Eight offsets, not a filled disc: a disc of radius four is fifty-odd
      // blits of a whole sheet, and on a cavalry sheet that is a hundred
      // megapixels of work for a one-pixel line nobody can tell apart.
      const r = 3;
      for (const [ox, oy] of [[-r, 0], [r, 0], [0, -r], [0, r],
                              [-r, -r], [r, -r], [-r, r], [r, r]]) {
        g.drawImage(sil, ox, oy);
      }
      g.globalCompositeOperation = 'destination-out';
      g.drawImage(src, 0, 0);             // leave only the ring around it
      out = c;
    }
  } catch (e) { out = null; }             // no canvas in the headless tests
  per[color] = out;
  return out;
}

// A frame from an animated layer, or null while it is still loading. Each
// building gets its own phase offset so a row of mills does not turn in step.
function animFrame(b, layer) {
  const phase = (G.time / layer.period + (b.id % 7) / 7) % 1;
  const i = Math.floor(phase * layer.frames) % layer.frames;
  const img = buildingImage(b.type, layer.name + '_' + String(i).padStart(2, '0'));
  return img && img.complete && img.naturalWidth ? img : null;
}

// The sprite is drawn so its recorded anchor sits on the footprint centre.
function drawBuildingSprite(ctx, b, g) {
  const info = Sprites.manifest && Sprites.manifest[b.type];
  const img = info && buildingImage(b.type);
  if (!info || !img || !img.complete || !img.naturalWidth) return false;
  const z = g.z;
  const w = info.sw * z, h = info.sh * z;
  const x = g.cx - info.ax * z;
  const y = g.cy - info.ay * z;

  if (!b.complete) {
    // under construction: only the lower part of the sprite, plus scaffolding
    const grow = Math.max(0.12, b.buildProgress);
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y + h * (1 - grow), w, h * grow);
    ctx.clip();
    ctx.globalAlpha = 0.85;
    ctx.drawImage(img, x, y, w, h);
    ctx.restore();
    ctx.globalAlpha = 1;
  } else {
    ctx.drawImage(img, x, y, w, h);
    // sails turning, a miller hauling sacks -- only on a finished building
    const unstaffed = !!b.def.workers && !b.workers;
    for (const layer of info.anim || []) {
      if (unstaffed && PERSON_LAYERS.has(layer.name)) continue;   // no one home
      const f = animFrame(b, layer);
      if (f) ctx.drawImage(f, x, y, w, h);
    }
  }
  return true;
}

function drawBuilding(ctx, b) {
  const g = buildingGeom(b);
  const look = lookFor(b.type);
  const color = G.players[b.owner].color;
  const prog = b.complete ? 1 : Math.max(0.12, b.buildProgress);
  const z = g.z;

  // ground footprint, tinted by the owner
  ctx.beginPath();
  ctx.moveTo(g.top.x, g.top.y); ctx.lineTo(g.right.x, g.right.y);
  ctx.lineTo(g.bottom.x, g.bottom.y); ctx.lineTo(g.left.x, g.left.y);
  ctx.closePath();
  const spriteImg = Sprites.manifest && Sprites.manifest[b.type] && buildingImage(b.type);
  const hasSprite = !!(spriteImg && spriteImg.naturalWidth);
  if (!hasSprite || !b.complete) {
    ctx.fillStyle = b.complete ? 'rgba(58,46,30,0.45)' : 'rgba(120,100,60,0.5)';
    ctx.fill();
  }
  ctx.strokeStyle = color;              // ownership stays a canvas overlay
  ctx.lineWidth = 1.5;
  ctx.stroke();

  // 3D sprite when we have one, procedural shapes otherwise
  const usedSprite = drawBuildingSprite(ctx, b, g);
  const apex = usedSprite
    ? { x: g.cx, y: g.cy - (Sprites.manifest[b.type].apex || 0) * z }
    : drawShape(ctx, b, g, look, prog, color);

  // Props only appear once the building stands: a half-built bakery has no
  // oven yet, which also makes construction progress readable at a glance.
  if (b.complete) {
    // With a sprite the static detail is already in the picture; only the
    // living parts stay on canvas -- smoke, turning sails, a beating hammer.
    const live = usedSprite ? LIVE_PROPS : null;
    for (const name of look.props) {
      if (live && live.indexOf(name) < 0) continue;
      const fn = PROPS[name];
      if (fn) fn(ctx, g, apex, z, color, b);
    }
    // a coloured pennant marks ownership on anything without its own banner
    if (look.props.indexOf('banner') < 0 && look.shape !== 'field' && look.shape !== 'wall') {
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(g.cx, apex.y - 3 * z, 2.6 * z, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = 'rgba(0,0,0,0.35)';
      ctx.lineWidth = 1;
      ctx.stroke();
    }
  } else if (!usedSprite) {
    ctx.strokeStyle = 'rgba(90,70,40,0.9)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(g.left.x, g.left.y - look.h * z * prog);
    ctx.lineTo(g.right.x, g.right.y - look.h * z * prog);
    ctx.moveTo(g.top.x, g.top.y - look.h * z * prog);
    ctx.lineTo(g.bottom.x, g.bottom.y - look.h * z * prog);
    ctx.stroke();
  }

  // Crew pips: one small box per worker slot, filled when it is manned. You
  // can see at a glance which workshops are running short-handed without
  // clicking a single one.
  if (b.complete && b.def.workers && Cam.zoom > 0.6) {
    const n = b.def.workers, have = b.workers || 0;
    const bw = 5 * z, gap = 1.6 * z;
    const total = n * bw + (n - 1) * gap;
    const sx = g.cx - total / 2, sy = apex.y - 22 * z;
    for (let i = 0; i < n; i++) {
      const x = sx + i * (bw + gap);
      ctx.fillStyle = i < have ? '#7fa8e0' : 'rgba(20,16,12,0.55)';
      ctx.fillRect(x, sy, bw, 7 * z);
      ctx.strokeStyle = 'rgba(0,0,0,0.55)';
      ctx.lineWidth = 1;
      ctx.strokeRect(x, sy, bw, 7 * z);
    }
  }

  // status pip: a red dot means this workshop has stopped
  if (b.complete && b.status && b.status !== 'ok' && Cam.zoom > 0.55) {
    ctx.fillStyle = '#e05555';
    ctx.beginPath();
    ctx.arc(g.cx + 12 * z, apex.y - 10 * z, 3.2 * z, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = 'rgba(0,0,0,0.5)'; ctx.lineWidth = 1; ctx.stroke();
  }

  if (b.hp < b.maxHp || !b.complete) {
    const w = 40 * z;
    drawBar(ctx, g.cx - w / 2, apex.y - 16 * z, w, 5 * z,
      b.complete ? b.hp / b.maxHp : b.buildProgress,
      b.complete ? '#3fbf4f' : '#e8c14a');
  }
}

function drawBar(ctx, x, y, w, h, ratio, color) {
  ctx.fillStyle = 'rgba(0,0,0,0.65)';
  ctx.fillRect(x - 1, y - 1, w + 2, h + 2);
  ctx.fillStyle = '#3a1010';
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = color;
  ctx.fillRect(x, y, w * U.clamp(ratio, 0, 1), h);
}

// ---------------------------------------------------------------------------
// ---------------------------------------------------------------------------
// Ships: hull, mast and sail, scaled by how big the vessel is. The sail carries
// the player colour, which is what you actually pick out at a distance.
function drawShip(ctx, u, p, s, color) {
  const big = u.def.pop >= 3 ? 1.35 : u.def.pop >= 2 ? 1.15 : 0.9;
  const L = 15 * s * big, Hh = 5 * s * big;
  const roll = Math.sin(G.time * 1.3 + u.id) * 0.9 * s;
  const dir = Math.cos(u.facing) >= 0 ? 1 : -1;
  const y = p.y - 2 * s + roll;

  // wake
  ctx.fillStyle = 'rgba(210,235,250,0.22)';
  ctx.beginPath();
  ctx.ellipse(p.x - dir * L * 0.7, y + 2 * s, L * 0.8, Hh * 0.7, 0, 0, Math.PI * 2);
  ctx.fill();

  // hull
  ctx.fillStyle = '#6b4a2c';
  ctx.beginPath();
  ctx.moveTo(p.x - L, y);
  ctx.quadraticCurveTo(p.x, y + Hh * 1.6, p.x + L, y);
  ctx.lineTo(p.x + L * 0.8, y - Hh * 0.7);
  ctx.lineTo(p.x - L * 0.8, y - Hh * 0.7);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = '#4e351e';
  ctx.beginPath();
  ctx.moveTo(p.x - L * 0.8, y - Hh * 0.7);
  ctx.lineTo(p.x + L * 0.8, y - Hh * 0.7);
  ctx.lineTo(p.x + L * 0.8, y - Hh * 0.2);
  ctx.lineTo(p.x - L * 0.8, y - Hh * 0.2);
  ctx.closePath();
  ctx.fill();

  // mast and sail
  const mastH = 22 * s * big;
  ctx.strokeStyle = '#5a3f26';
  ctx.lineWidth = 1.8 * s;
  ctx.beginPath();
  ctx.moveTo(p.x, y - Hh * 0.6);
  ctx.lineTo(p.x, y - Hh - mastH);
  ctx.stroke();

  if (u.def.sails !== false) {
    ctx.fillStyle = '#e8e2d2';
    ctx.beginPath();
    ctx.moveTo(p.x - 1 * s, y - Hh - mastH * 0.95);
    ctx.quadraticCurveTo(p.x + dir * 12 * s * big, y - Hh - mastH * 0.5,
                         p.x - 1 * s, y - Hh - mastH * 0.12);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(p.x - 1 * s, y - Hh - mastH * 0.95);
    ctx.quadraticCurveTo(p.x + dir * 8 * s * big, y - Hh - mastH * 0.72,
                         p.x - 1 * s, y - Hh - mastH * 0.55);
    ctx.closePath();
    ctx.fill();
  }
  // pennant
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(p.x, y - Hh - mastH);
  ctx.lineTo(p.x + dir * 8 * s, y - Hh - mastH + 2.5 * s);
  ctx.lineTo(p.x, y - Hh - mastH + 5 * s);
  ctx.closePath();
  ctx.fill();

  if (u.hp < u.maxHp) drawBar(ctx, p.x - 13 * s, p.y - 34 * s, 26 * s, 3.5 * s, u.hp / u.maxHp, '#3fbf4f');
  if (G.selection.has('u' + u.id)) {
    ctx.strokeStyle = '#e8f5c8';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, L * 1.1, Hh * 1.4, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
}

// ---------------------------------------------------------------------------
// Horses.
//
// Drawn as an actual animal rather than a blob: barrel chest, arched neck,
// wedge head with muzzle and ears, mane and tail, and four legs on a two-beat
// gait. Coat colour is picked from the unit id so a group of cavalry does not
// look cloned, and the saddle blanket carries the player colour.
// ---------------------------------------------------------------------------
const HORSE_COATS = [
  { body: '#6f4a2a', shade: '#57381f', hair: '#2e2015' },   // bay
  { body: '#8a5a30', shade: '#6d4423', hair: '#3d2a17' },   // chestnut
  { body: '#3a3330', shade: '#2a2422', hair: '#191413' },   // black
  { body: '#9b968e', shade: '#7e7972', hair: '#5b5751' },   // grey
  { body: '#c9a877', shade: '#a98a5e', hair: '#4a3a24' },   // dun
];

function drawHorse(ctx, p, s, dir, u, playerColor) {
  const coat = HORSE_COATS[u.id % HORSE_COATS.length];
  const moving = !!u.path;
  // legs swing while walking, breathe gently while standing
  const gait = moving ? u.anim * 1.15 : G.time * 1.6 + u.id;
  const swing = moving ? Math.sin(gait) : Math.sin(gait) * 0.12;
  const swing2 = moving ? Math.sin(gait + Math.PI) : Math.sin(gait + Math.PI) * 0.12;
  const lift = moving ? Math.abs(Math.sin(gait * 2)) * 1.2 * s : 0;

  const bx = p.x, by = p.y - 11 * s - lift * 0.4;     // barrel centre
  const F = dir;                                       // +1 faces right

  // --- shadow -------------------------------------------------------------
  ctx.fillStyle = 'rgba(0,0,0,0.26)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1 * s, 13 * s, 4.6 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  // --- far legs (drawn first so they sit behind the barrel) ---------------
  const leg = (ox, oy, ang, len, col) => {
    ctx.strokeStyle = col;
    ctx.lineWidth = 2.5 * s;
    ctx.lineCap = 'round';
    const kx = bx + ox * F, ky = by + oy;
    const mx = kx + Math.sin(ang) * len * 0.5 * s * F;
    const my = ky + Math.cos(ang * 0.5) * len * 0.5 * s;
    const ex = mx + Math.sin(ang * 0.6) * len * 0.5 * s * F;
    const ey = p.y - 0.5 * s;
    ctx.beginPath();
    ctx.moveTo(kx, ky);
    ctx.quadraticCurveTo(mx, my, ex, ey);
    ctx.stroke();
    ctx.lineCap = 'butt';
    return { x: ex, y: ey };
  };

  const hoofFar = coat.shade;
  leg(6.5 * 1, 2.5 * s, swing2 * 0.5, 11, hoofFar);      // far fore
  leg(-6.5 * 1, 2.5 * s, swing * 0.5, 11, hoofFar);      // far hind

  // --- tail ---------------------------------------------------------------
  ctx.strokeStyle = coat.hair;
  ctx.lineWidth = 3 * s;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(bx - 9 * s * F, by - 1 * s);
  ctx.quadraticCurveTo(
    bx - 13 * s * F, by + 2 * s + swing * 0.8 * s,
    bx - 12 * s * F, by + 8 * s);
  ctx.stroke();
  ctx.lineCap = 'butt';

  // --- barrel -------------------------------------------------------------
  ctx.fillStyle = coat.body;
  ctx.beginPath();
  ctx.ellipse(bx, by, 10.5 * s, 5.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // hindquarters
  ctx.beginPath();
  ctx.ellipse(bx - 7 * s * F, by - 0.6 * s, 5.2 * s, 5.2 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // belly shading
  ctx.fillStyle = coat.shade;
  ctx.beginPath();
  ctx.ellipse(bx, by + 2.4 * s, 9 * s, 2.6 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  // --- neck and head ------------------------------------------------------
  const nx = bx + 7.5 * s * F, ny = by - 2.5 * s;       // neck base
  const hx = bx + 13.5 * s * F, hy = by - 10 * s;       // poll (top of head)
  ctx.fillStyle = coat.body;
  ctx.beginPath();
  ctx.moveTo(nx - 2.5 * s * F, ny + 3 * s);
  ctx.quadraticCurveTo(nx + 3 * s * F, ny - 4 * s, hx - 0.5 * s * F, hy + 1 * s);
  ctx.lineTo(hx + 2.5 * s * F, hy + 3.5 * s);
  ctx.quadraticCurveTo(nx + 4 * s * F, ny + 1 * s, nx + 1 * s * F, ny + 4 * s);
  ctx.closePath();
  ctx.fill();

  // head: wedge from poll down to the muzzle
  ctx.beginPath();
  ctx.moveTo(hx - 1.5 * s * F, hy - 0.5 * s);
  ctx.lineTo(hx + 3.5 * s * F, hy + 0.5 * s);
  ctx.lineTo(hx + 5.2 * s * F, hy + 4.6 * s);
  ctx.lineTo(hx + 2.2 * s * F, hy + 5.4 * s);
  ctx.lineTo(hx - 1.2 * s * F, hy + 3 * s);
  ctx.closePath();
  ctx.fill();
  // muzzle
  ctx.fillStyle = coat.shade;
  ctx.beginPath();
  ctx.ellipse(hx + 4.2 * s * F, hy + 4.6 * s, 1.8 * s, 1.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // eye
  ctx.fillStyle = '#15100c';
  ctx.beginPath();
  ctx.arc(hx + 1.6 * s * F, hy + 1.9 * s, 0.7 * s, 0, Math.PI * 2);
  ctx.fill();
  // ears
  ctx.fillStyle = coat.body;
  for (let i = 0; i < 2; i++) {
    const ex2 = hx + (-0.6 + i * 1.7) * s * F;
    ctx.beginPath();
    ctx.moveTo(ex2, hy);
    ctx.lineTo(ex2 + 0.9 * s * F, hy - 2.6 * s);
    ctx.lineTo(ex2 + 1.7 * s * F, hy + 0.4 * s);
    ctx.closePath();
    ctx.fill();
  }
  // mane along the crest
  ctx.strokeStyle = coat.hair;
  ctx.lineWidth = 2.6 * s;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(nx - 1 * s * F, ny - 1 * s);
  ctx.quadraticCurveTo(nx + 4 * s * F, ny - 5 * s, hx - 0.5 * s * F, hy + 0.5 * s);
  ctx.stroke();
  ctx.lineCap = 'butt';

  // --- saddle blanket in the player colour --------------------------------
  ctx.fillStyle = playerColor;
  ctx.beginPath();
  ctx.moveTo(bx - 4 * s * F, by - 4.4 * s);
  ctx.lineTo(bx + 4.5 * s * F, by - 3.6 * s);
  ctx.lineTo(bx + 3.5 * s * F, by + 2.2 * s);
  ctx.lineTo(bx - 5 * s * F, by + 1.4 * s);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = shade(playerColor, -55);
  ctx.fillRect(bx - 2 * s * F - 1 * s, by - 4.6 * s, 2 * s, 1.6 * s);

  // --- near legs ----------------------------------------------------------
  leg(7.5, 2.2 * s, swing * 0.75, 12, coat.body);        // near fore
  leg(-5.5, 2.2 * s, swing2 * 0.75, 12, coat.body);      // near hind
}

// ---------------------------------------------------------------------------
// Villager work animations.
//
// Each action gets its own tool, swing arc and tempo, driven by `u.anim` (which
// the simulation advances only while the unit is actually working). So a
// villager standing at a tree really is swinging, and one that stopped is not.
// ---------------------------------------------------------------------------
const ACTIONS = {
  chop:   { tool: 'axe',     from: -1.15, to: 0.55, speed: 1.0, lean: 0.10, dust: '#6b4a24' },
  mine:   { tool: 'pick',    from: -1.35, to: 0.45, speed: 0.85, lean: 0.16, dust: '#b0b0bb' },
  forage: { tool: 'hand',    from: -0.15, to: 0.75, speed: 0.7, lean: 0.42, dust: null },
  farm:   { tool: 'hoe',     from: -0.80, to: 0.65, speed: 0.75, lean: 0.34, dust: '#7a6238' },
  hunt:   { tool: 'spear',   from: -0.45, to: 0.35, speed: 1.25, lean: 0.14, dust: null },
  build:  { tool: 'hammer',  from: -0.95, to: 0.35, speed: 1.5, lean: 0.12, dust: '#c9b98c' },
};

function drawTool(ctx, kind, hx, hy, ang, s) {
  const c = Math.cos(ang), sn = Math.sin(ang);
  const len = kind === 'spear' ? 17 : kind === 'hoe' ? 14 : 12;
  const ex = hx + c * len * s, ey = hy + sn * len * s;

  if (kind === 'hand') return;                       // bare-handed picking

  ctx.strokeStyle = '#8a6533';                       // wooden handle
  ctx.lineWidth = 2.3 * s;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(hx, hy);
  ctx.lineTo(ex, ey);
  ctx.stroke();
  ctx.lineCap = 'butt';

  const px = -sn, py = c;                            // perpendicular to the shaft
  ctx.fillStyle = kind === 'hoe' ? '#6d5636' : '#dfe4ec';
  ctx.strokeStyle = 'rgba(30,30,36,.55)';
  ctx.lineWidth = 1 * s;
  ctx.beginPath();
  if (kind === 'axe') {
    ctx.moveTo(ex + px * 4.2 * s, ey + py * 4.2 * s);
    ctx.lineTo(ex + c * 5.0 * s, ey + sn * 5.0 * s);
    ctx.lineTo(ex - px * 4.2 * s, ey - py * 4.2 * s);
    ctx.lineTo(ex - c * 1.2 * s, ey - sn * 1.2 * s);
  } else if (kind === 'pick') {
    ctx.moveTo(ex + px * 5.4 * s, ey + py * 5.4 * s);
    ctx.lineTo(ex + c * 1.6 * s, ey + sn * 1.6 * s);
    ctx.lineTo(ex - px * 5.4 * s, ey - py * 5.4 * s);
    ctx.lineTo(ex - c * 1.4 * s, ey - sn * 1.4 * s);
  } else if (kind === 'hammer') {
    ctx.rect(ex - 3.2 * s, ey - 2.8 * s, 6.4 * s, 5.6 * s);
  } else if (kind === 'hoe') {
    ctx.moveTo(ex, ey);
    ctx.lineTo(ex + px * 4.4 * s, ey + py * 4.4 * s);
    ctx.lineTo(ex + px * 4.0 * s + c * 2.4 * s, ey + py * 4.0 * s + sn * 2.4 * s);
    ctx.lineTo(ex + c * 2.2 * s, ey + sn * 2.2 * s);
  } else if (kind === 'spear') {
    ctx.moveTo(ex + c * 4.5 * s, ey + sn * 4.5 * s);
    ctx.lineTo(ex + px * 1.7 * s, ey + py * 1.7 * s);
    ctx.lineTo(ex - px * 1.7 * s, ey - py * 1.7 * s);
  }
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
}

// Sleepy "z"s drifting up from an idle villager.
function drawIdleZs(ctx, p, s, seed) {
  const t = G.time * 0.55 + seed * 0.37;
  ctx.font = `bold ${Math.round(9 * s)}px Georgia, serif`;
  ctx.textAlign = 'center';
  for (let i = 0; i < 3; i++) {
    const k = (t + i * 0.33) % 1;                     // 0..1 lifetime
    const a = Math.sin(k * Math.PI);                  // fade in and out
    if (a <= 0.02) continue;
    ctx.globalAlpha = a * 0.85;
    ctx.fillStyle = '#e8f0ff';
    ctx.fillText('z',
      p.x + 7 * s + Math.sin(k * 4 + i) * 3 * s,
      p.y - 20 * s - k * 20 * s);
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}

const CarryIcon = { img: {} };

function carryIcon(res) {
  if (res in CarryIcon.img) return CarryIcon.img[res];
  let img = null;
  try {
    if (typeof document !== 'undefined' && typeof XMLSerializer === 'function') {
      const xml = new XMLSerializer().serializeToString(resIconSvg(res, 24));
      img = new Image();
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(xml);
    }
  } catch (e) { img = null; }             // no DOM in the headless tests
  CarryIcon.img[res] = img;
  return img;
}

function drawUnit(ctx, u) {
  const z = Cam.zoom;
  const p = toScreen(u.x, u.y);
  const color = G.players[u.owner].color;
  const s = z;

  // shadow
  ctx.fillStyle = 'rgba(0,0,0,0.25)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1 * s, 7 * s, 3.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  // A ship or a siege engine covers more than the tile it stands on. Nothing
  // special is needed for that: the sheet knows its own cell and where the
  // origin sits inside it, so the hull hangs off the tile the same way a
  // building's roof does.
  const facing = Math.cos(u.facing) >= 0 ? 1 : -1;
  const bigSprite = (u.def.ship || u.def.siege)
    && drawVillagerSprite(ctx, u, p, s, color, facing, false);
  if (u.def.ship) {
    if (!bigSprite) drawShip(ctx, u, p, s, color);
    return;
  }

  const bob = Math.sin(u.anim) * 1.2 * s;
  const isVill = u.type === 'villager';
  const h = (u.def.siege ? 12 : isVill ? 16 : 18) * s;

  if (u.def.siege) {
    if (bigSprite) { /* the sheet already carries frame, wheels and arm */ } else {
    ctx.fillStyle = '#6b4c2a';
    ctx.fillRect(p.x - 11 * s, p.y - 12 * s, 22 * s, 11 * s);
    ctx.fillStyle = '#3c2b17';
    ctx.beginPath(); ctx.arc(p.x - 7 * s, p.y - 1 * s, 3.5 * s, 0, Math.PI * 2);
    ctx.arc(p.x + 7 * s, p.y - 1 * s, 3.5 * s, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = color;
    ctx.fillRect(p.x - 11 * s, p.y - 15 * s, 22 * s, 3.5 * s);
    }
  } else {
    const dx = Math.cos(u.facing) >= 0 ? 1 : -1;
    const act = isVill ? ACTIONS[u.act] : null;
    const resting = isVill && !u.act && u.order.type === 'idle';

    // Where a rendered sheet exists it replaces the vector figure entirely.
    // Everything after this block -- carried goods, health, selection -- still
    // applies, so the two paths stay interchangeable.
    const sprited = !u.def.siege
      && drawVillagerSprite(ctx, u, p, s, color, dx, resting);
    if (u.def.cavalry && !sprited) {
      drawHorse(ctx, p, s, dx, u, color);
    }

    // Resting villagers sit down; working ones lean into the swing.
    const sit = resting ? 6 * s : 0;
    const lean = act ? act.lean : 0;
    const baseY = (u.def.cavalry ? p.y - 15 * s : p.y - 2 * s) + sit;
    const bodyH = resting ? h * 0.62 : h;
    const tilt = lean * dx;                    // shifts the shoulders forward

    if (sprited) {
      // the sheet already carries the body, the tool and the stance
    } else if (resting) {                      // legs stretched out in front
      ctx.strokeStyle = '#7a5c33';
      ctx.lineWidth = 2.2 * s;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(p.x, baseY);
      ctx.lineTo(p.x + dx * 7 * s, baseY + 1.5 * s);
      ctx.stroke();
      ctx.lineCap = 'butt';
    }

    const shoulderX = p.x + tilt * 10 * s;
    if (!sprited) {
      // body
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.moveTo(p.x - 4.5 * s, baseY + bob);
      ctx.lineTo(p.x + 4.5 * s, baseY + bob);
      ctx.lineTo(shoulderX + 3.2 * s, baseY - bodyH + bob);
      ctx.lineTo(shoulderX - 3.2 * s, baseY - bodyH + bob);
      ctx.closePath();
      ctx.fill();

      // head
      const headX = shoulderX + tilt * 4 * s;
      const headY = baseY - bodyH - 3 * s + bob;
      ctx.fillStyle = '#e2b98f';
      ctx.beginPath();
      ctx.arc(headX, headY, 3.2 * s, 0, Math.PI * 2);
      ctx.fill();
      // helmet / hat
      ctx.fillStyle = isVill ? '#8a6b3f' : shade(color, -60);
      ctx.beginPath();
      ctx.arc(headX, headY - 1 * s, 3.4 * s, Math.PI, Math.PI * 2);
      ctx.fill();
    }

    if (act && !sprited) {
      // swing the tool along its arc; u.anim only advances while working
      const phase = (Math.sin(u.anim * act.speed) + 1) / 2;
      const ang = U.lerp(act.from, act.to, phase) * dx + (dx < 0 ? Math.PI : 0);
      const hx = shoulderX + dx * 3 * s, hy = baseY - bodyH * 0.62 + bob;
      drawTool(ctx, act.tool, hx, hy, ang, s);
      // a puff of debris at the bottom of each stroke
      if (act.dust && phase > 0.88) {
        ctx.fillStyle = act.dust;
        ctx.globalAlpha = 0.55;
        for (let i = 0; i < 3; i++) {
          ctx.beginPath();
          ctx.arc(p.x + dx * (9 + i * 2.5) * s, baseY - (1 + i * 1.6) * s, (1.6 - i * 0.35) * s, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }
    } else if (!isVill && !sprited) {
      // soldier weapon -- only the vector stand-in needs one drawn on; a
      // sheet already has the sword, the pike or the bow in his hands
      ctx.strokeStyle = '#d8d8e0';
      ctx.lineWidth = 1.7 * s;
      ctx.beginPath();
      if (u.def.ranged) {
        ctx.arc(p.x + dx * 6 * s, baseY - bodyH * 0.55 + bob, 5 * s, -1.1, 1.1);
      } else {
        ctx.moveTo(p.x + dx * 5 * s, baseY - 2 * s + bob);
        ctx.lineTo(p.x + dx * 7 * s, baseY - bodyH - 4 * s + bob);
      }
      ctx.stroke();
    }

    if (resting) drawIdleZs(ctx, p, s, u.id);
  }

  // What he is carrying, as the good itself. src/res_icons.js already draws
  // all 43 of them for the resource bar; rasterising one per kind and caching
  // it costs nothing and beats a coloured square.
  if (u.carrying && u.carrying.amount > 0.5) {
    const ic = carryIcon(u.carrying.res);
    if (ic && ic.complete && ic.naturalWidth) {
      ctx.drawImage(ic, p.x + 3 * s, p.y - 26 * s, 11 * s, 11 * s);
    } else {
      ctx.fillStyle = resColor(u.carrying.res);
      ctx.fillRect(p.x + 5 * s, p.y - 20 * s, 5 * s, 5 * s);
    }
  }

  // health bar
  if (u.hp < u.maxHp) {
    drawBar(ctx, p.x - 11 * s, p.y - 30 * s, 22 * s, 3.5 * s, u.hp / u.maxHp, '#3fbf4f');
  }

  // selection ring
  if (G.selection.has('u' + u.id)) {
    ctx.strokeStyle = '#e8f5c8';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, 11 * s, 5.5 * s, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
}

// ---------------------------------------------------------------------------
// ---------------------------------------------------------------------------
// Occlusion silhouettes.
//
// A unit standing behind a building is drawn first and then painted over, so it
// simply vanishes. Everything that a building hides gets a silhouette in the
// owner's colour drawn on top, the way the original does it -- otherwise you
// lose villagers behind your own town centre.
// ---------------------------------------------------------------------------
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

// ---------------------------------------------------------------------------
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

// ---------------------------------------------------------------------------
// Minimap
// ---------------------------------------------------------------------------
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
