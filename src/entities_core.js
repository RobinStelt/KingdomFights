// ---------------------------------------------------------------------------
// entities_core.js - small helpers shared across the entities_*.js modules:
// geometry against buildings (which occupy rects, not points), the spatial
// hash used for separation and target acquisition, and a couple of constants.
// Operates on the global game state object `G` created in game.js.
// ---------------------------------------------------------------------------
'use strict';

const CARRY_CAP = 10;

// Which work animation a resource type implies. Purely presentational: the
// renderer reads `unit.act`, the simulation never branches on it.
const ACT_BY_NODE = {
  tree: 'chop', gold: 'mine', stone: 'mine',
  berry: 'forage', sheep: 'hunt', boar: 'hunt', deer: 'hunt', hare: 'hunt',
};

function resColor(r) {
  return r === 'food' ? '#e05c5c' : r === 'wood' ? '#8b5a2b' : r === 'gold' ? '#f0c040' : '#c9c9d1';
}

// ---------------------------------------------------------------------------
// Geometry against buildings (which occupy rects)
// ---------------------------------------------------------------------------
function entityCenter(e) {
  return e.kind === 'building' ? { x: e.cx, y: e.cy } : { x: e.x, y: e.y };
}
function edgeDistance(u, e) {
  if (e.kind === 'unit') return U.dist(u.x, u.y, e.x, e.y);
  const nx = U.clamp(u.x, e.x, e.x + e.w);
  const ny = U.clamp(u.y, e.y, e.y + e.h);
  return U.dist(u.x, u.y, nx, ny);
}
function nodeDistance(u, n) {
  return U.dist(u.x, u.y, n.x + 0.5, n.y + 0.5);
}

function getEntity(id, kind) {
  if (kind === 'building') { const b = G.buildingById.get(id); return b && !b.dead ? b : null; }
  const u = G.unitById.get(id); return u && !u.dead ? u : null;
}

// ---------------------------------------------------------------------------
// Spatial hash used for separation + target acquisition
// ---------------------------------------------------------------------------
const HASH_CELL = 4;
function rebuildHash() {
  const map = G.hash;
  map.clear();
  for (const u of G.units) {
    if (u.dead) continue;
    const k = ((u.y / HASH_CELL) | 0) * 1000 + ((u.x / HASH_CELL) | 0);
    let arr = map.get(k);
    if (!arr) { arr = []; map.set(k, arr); }
    arr.push(u);
  }
}
function nearbyUnits(x, y, r, out) {
  out.length = 0;
  const c0x = ((x - r) / HASH_CELL) | 0, c1x = ((x + r) / HASH_CELL) | 0;
  const c0y = ((y - r) / HASH_CELL) | 0, c1y = ((y + r) / HASH_CELL) | 0;
  for (let cy = c0y; cy <= c1y; cy++) {
    for (let cx = c0x; cx <= c1x; cx++) {
      const arr = G.hash.get(cy * 1000 + cx);
      if (arr) for (const u of arr) out.push(u);
    }
  }
  return out;
}

const _scratch = [];
function findEnemyNear(u, radius) {
  let best = null, bestD = radius;
  nearbyUnits(u.x, u.y, radius, _scratch);
  for (const o of _scratch) {
    if (o.dead || o.owner === u.owner || o.owner === G.GAIA) continue;
    const d = U.dist(u.x, u.y, o.x, o.y);
    if (d < bestD) { bestD = d; best = o; }
  }
  if (best) return best;
  // buildings (cheaper: scan list, there are far fewer)
  for (const b of G.buildings) {
    if (b.dead || b.owner === u.owner) continue;
    const d = edgeDistance(u, b);
    if (d < bestD) { bestD = d; best = b; }
  }
  return best;
}
