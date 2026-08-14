// ---------------------------------------------------------------------------
// render_core.js - camera, projection and small drawing utilities shared by
// every render_*.js module (ground, sprites, units, buildings, effects, ...).
// ---------------------------------------------------------------------------
'use strict';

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

function shade(hex, amt) {
  const n = parseInt(hex.slice(1), 16);
  let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  r = U.clamp(Math.round(r + amt), 0, 255);
  g = U.clamp(Math.round(g + amt), 0, 255);
  b = U.clamp(Math.round(b + amt), 0, 255);
  return `rgb(${r},${g},${b})`;
}

function drawBar(ctx, x, y, w, h, ratio, color) {
  ctx.fillStyle = 'rgba(0,0,0,0.65)';
  ctx.fillRect(x - 1, y - 1, w + 2, h + 2);
  ctx.fillStyle = '#3a1010';
  ctx.fillRect(x, y, w, h);
  ctx.fillStyle = color;
  ctx.fillRect(x, y, w * U.clamp(ratio, 0, 1), h);
}
