// ---------------------------------------------------------------------------
// utils.js - math helpers, RNG, pathfinding
// ---------------------------------------------------------------------------
'use strict';

const U = {};

U.clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
U.lerp = (a, b, t) => a + (b - a) * t;

// ---------------------------------------------------------------------------
// LOCKSTEP DETERMINISM
//
// Every client runs the same simulation and only commands travel over the wire,
// so identical inputs must produce bit-identical state on every machine. IEEE-754
// guarantees that for + - * / and sqrt, but NOT for Math.hypot, pow, sin, cos or
// atan2 -- those are implementation-defined and drift between engines/versions.
// Nothing below this line may call them, and nothing in the simulation may call
// Math.random(): use the seeded rng on G instead.
//
// (Math.atan2 remains in the codebase only for `unit.facing`, which is read by
// the renderer and never by the simulation.)
// ---------------------------------------------------------------------------
U.dist = (ax, ay, bx, by) => {
  const dx = bx - ax, dy = by - ay;
  return Math.sqrt(dx * dx + dy * dy);
};
U.dist2 = (ax, ay, bx, by) => {
  const dx = bx - ax, dy = by - ay;
  return dx * dx + dy * dy;
};

// Exponential backoff steps, precomputed as literals so no Math.pow is needed.
U.BACKOFF = [0.5, 0.9, 1.62, 2.916, 5.249, 8, 8, 8, 8, 8];
U.backoff = (n) => U.BACKOFF[n < 0 ? 0 : n >= U.BACKOFF.length ? U.BACKOFF.length - 1 : n];

// Uniform direction on the unit circle without trigonometry: rejection-sample
// the unit disc, then normalise with sqrt (which IS exactly specified).
U.randomDir = function (rng) {
  for (let i = 0; i < 24; i++) {
    const x = rng() * 2 - 1, y = rng() * 2 - 1;
    const l2 = x * x + y * y;
    if (l2 > 1e-4 && l2 <= 1) {
      const l = Math.sqrt(l2);
      return { x: x / l, y: y / l };
    }
  }
  return { x: 1, y: 0 };
};

// deterministic RNG (mulberry32) so a seed reproduces a map.
// `state`/`seedState` expose the single word the generator carries, which is
// what a savegame has to write down: the seed alone only reproduces the stream
// from its beginning, not from the tick the player saved at.
U.makeRng = function (seed) {
  let a = seed >>> 0;
  const rng = function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  rng.state = () => a >>> 0;
  rng.seedState = (s) => { a = s | 0; };
  return rng;
};

U.pick = (rng, arr) => arr[Math.floor(rng() * arr.length) % arr.length];
U.randInt = (rng, a, b) => a + Math.floor(rng() * (b - a + 1));

// ---------------------------------------------------------------------------
// Binary heap for A*
// ---------------------------------------------------------------------------
class MinHeap {
  constructor() { this.items = []; }
  get size() { return this.items.length; }
  push(node, prio) {
    const it = this.items;
    it.push({ node, prio });
    let i = it.length - 1;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (it[p].prio <= it[i].prio) break;
      const t = it[p]; it[p] = it[i]; it[i] = t;
      i = p;
    }
  }
  pop() {
    const it = this.items;
    const top = it[0];
    const last = it.pop();
    if (it.length > 0) {
      it[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1;
        let s = i;
        if (l < it.length && it[l].prio < it[s].prio) s = l;
        if (r < it.length && it[r].prio < it[s].prio) s = r;
        if (s === i) break;
        const t = it[s]; it[s] = it[i]; it[i] = t;
        i = s;
      }
    }
    return top.node;
  }
}
U.MinHeap = MinHeap;

// ---------------------------------------------------------------------------
// A* over a passability callback. Returns array of {x,y} tile centers or null.
// `maxNodes` bounds the search so a blocked goal cannot stall the frame.
// ---------------------------------------------------------------------------
// Planning budget: A* node expansions allowed per simulation TICK. Movement code
// checks `U.stats.budget` before planning so a huge army can never blow the frame
// time -- deferred units simply keep walking their old path.
//
// This must be per tick, not per rendered frame: in lockstep a client running at
// 30 fps would otherwise grant a different budget than one at 144 fps, units
// would plan different paths, and the clients would desync.
U.stats = { pathCalls: 0, pathNodes: 0, pathFail: 0, budget: 6000 };
U.resetPathBudget = function (n) { U.stats.budget = n; };

U.findPath = function (grid, sx, sy, gx, gy, opts) {
  opts = opts || {};
  U.stats.pathCalls++;
  const W = grid.w, H = grid.h;
  const maxNodes = opts.maxNodes || 4000;
  const passable = opts.passable || ((x, y) => grid.passable(x, y));
  // goal tolerance: stop when within `near` tiles of the goal
  const near = opts.near || 0;

  sx = Math.floor(sx); sy = Math.floor(sy);
  gx = Math.floor(gx); gy = Math.floor(gy);
  if (sx === gx && sy === gy) return [];
  if (sx < 0 || sy < 0 || sx >= W || sy >= H) return null;

  const idx = (x, y) => y * W + x;
  const came = new Map();
  const gScore = new Map();
  const open = new MinHeap();
  const closed = new Set();

  const h = (x, y) => {
    // octile distance
    const dx = Math.abs(x - gx), dy = Math.abs(y - gy);
    return (dx + dy) + (Math.SQRT2 - 2) * Math.min(dx, dy);
  };

  const start = idx(sx, sy);
  gScore.set(start, 0);
  open.push(start, h(sx, sy));

  let expanded = 0;
  let best = start, bestH = h(sx, sy);

  const DIRS = [
    [1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1],
    [1, 1, Math.SQRT2], [1, -1, Math.SQRT2], [-1, 1, Math.SQRT2], [-1, -1, Math.SQRT2],
  ];

  while (open.size > 0 && expanded < maxNodes) {
    const cur = open.pop();
    if (closed.has(cur)) continue;
    closed.add(cur);
    expanded++;
    U.stats.pathNodes++;
    U.stats.budget--;

    const cx = cur % W, cy = (cur / W) | 0;
    const hc = h(cx, cy);
    if (hc < bestH) { bestH = hc; best = cur; }

    if ((cx === gx && cy === gy) || (near > 0 && Math.max(Math.abs(cx - gx), Math.abs(cy - gy)) <= near)) {
      return U._reconstruct(came, cur, W);
    }

    const gc = gScore.get(cur);
    for (let d = 0; d < 8; d++) {
      const nx = cx + DIRS[d][0], ny = cy + DIRS[d][1];
      if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
      if (!passable(nx, ny)) continue;
      // no cutting corners diagonally
      if (d >= 4 && (!passable(cx + DIRS[d][0], cy) || !passable(cx, cy + DIRS[d][1]))) continue;
      const ni = idx(nx, ny);
      if (closed.has(ni)) continue;
      const ng = gc + DIRS[d][2];
      const old = gScore.get(ni);
      if (old === undefined || ng < old) {
        gScore.set(ni, ng);
        came.set(ni, cur);
        open.push(ni, ng + h(nx, ny) * 1.05);
      }
    }
  }
  // no full path: walk toward the closest node we reached
  if (best !== start) return U._reconstruct(came, best, W);
  return null;
};

U._reconstruct = function (came, node, W) {
  const out = [];
  let cur = node;
  while (cur !== undefined) {
    out.push({ x: (cur % W) + 0.5, y: ((cur / W) | 0) + 0.5 });
    cur = came.get(cur);
  }
  out.reverse();
  out.shift(); // drop the tile we're standing on
  return out;
};

// ---------------------------------------------------------------------------
// Isometric projection helpers
// ---------------------------------------------------------------------------
U.TILE_W = 64;
U.TILE_H = 32;

// tile/world coords (float, in tiles) -> screen space (before camera)
U.worldToIso = function (wx, wy) {
  return {
    x: (wx - wy) * (U.TILE_W / 2),
    y: (wx + wy) * (U.TILE_H / 2),
  };
};

// screen space -> world tiles
U.isoToWorld = function (sx, sy) {
  return {
    x: (sy / (U.TILE_H / 2) + sx / (U.TILE_W / 2)) / 2,
    y: (sy / (U.TILE_H / 2) - sx / (U.TILE_W / 2)) / 2,
  };
};

U.fmt = (n) => Math.floor(n).toString();

// ring of tiles around a rect, used to find a free spawn/adjacent tile
U.ringTiles = function (x, y, w, h, r) {
  const out = [];
  const x0 = x - r, y0 = y - r, x1 = x + w - 1 + r, y1 = y + h - 1 + r;
  for (let i = x0; i <= x1; i++) { out.push({ x: i, y: y0 }); out.push({ x: i, y: y1 }); }
  for (let j = y0 + 1; j < y1; j++) { out.push({ x: x0, y: j }); out.push({ x: x1, y: j }); }
  return out;
};

if (typeof module !== 'undefined') module.exports = U;
