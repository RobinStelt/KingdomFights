// ---------------------------------------------------------------------------
// entities_movement.js - path following, approaching a target within range,
// and the local separation nudge that keeps a crowd from overlapping.
// ---------------------------------------------------------------------------
'use strict';

function issueMove(u, tx, ty, opts) {
  opts = opts || {};
  const w = G.world;
  let gx = Math.floor(tx), gy = Math.floor(ty);
  if (!w.passable(gx, gy)) {
    const t = w.findFreeTile(gx, gy, 8);
    if (t) { gx = t.x; gy = t.y; } else return false;
  }
  const path = U.findPath(w, u.x, u.y, gx, gy, { near: opts.near || 0, maxNodes: opts.maxNodes || 2000 });
  if (!path) { u.path = null; u.repathT = 3; return false; }
  u.path = path;
  u.pathIdx = 0;
  u.repathT = 0;
  u.stuck = 0;
  return true;
}

function followPath(u, dt) {
  if (!u.path || u.pathIdx >= u.path.length) { u.path = null; return true; }
  const wp = u.path[u.pathIdx];
  const dx = wp.x - u.x, dy = wp.y - u.y;
  const d = Math.sqrt(dx * dx + dy * dy);
  if (d < 0.14) {
    u.pathIdx++;
    if (u.pathIdx >= u.path.length) { u.path = null; return true; }
    return false;
  }
  let sp = speedOf(u) * dt;
  const rt = G.world.road[G.world.i(Math.floor(u.x), Math.floor(u.y))];
  if (rt) sp *= rt === 2 ? 1.85 : 1.45;      // dirt track vs paved road
  const nx = u.x + (dx / d) * Math.min(sp, d);
  const ny = u.y + (dy / d) * Math.min(sp, d);
  u.facing = Math.atan2(dy, dx);
  u.anim += sp * 6;

  if (G.world.passable(Math.floor(nx), Math.floor(ny))) {
    u.x = nx; u.y = ny;
    u.stuck = 0;
  } else {
    // try sliding along one axis
    if (G.world.passable(Math.floor(nx), Math.floor(u.y))) u.x = nx;
    else if (G.world.passable(Math.floor(u.x), Math.floor(ny))) u.y = ny;
    else u.stuck += dt;
    if (u.stuck > 0.4) {
      u.stuck = 0;
      const last = u.path[u.path.length - 1];
      if (!issueMove(u, last.x, last.y, { near: 1 })) u.path = null;
    }
  }
  return false;
}

// Pick a concrete walkable tile from which (tx,ty) is within `range`.
// Returns the candidate closest to the unit, or the nearest walkable tile if
// nothing inside the range is reachable.
function pickApproachTile(u, tx, ty, range) {
  const w = G.world;
  const cx = Math.floor(tx), cy = Math.floor(ty);
  const maxR = Math.ceil(range) + 2;
  let best = null, bestD = Infinity;
  let fallback = null, fallbackD = Infinity;
  for (let r = 0; r <= maxR; r++) {
    const tiles = r === 0 ? [{ x: cx, y: cy }] : U.ringTiles(cx, cy, 1, 1, r);
    for (const t of tiles) {
      if (!w.passable(t.x, t.y)) continue;
      const du = U.dist(u.x, u.y, t.x + 0.5, t.y + 0.5);
      const dt2 = U.dist(t.x + 0.5, t.y + 0.5, tx, ty);
      if (dt2 <= range) {
        if (du < bestD) { bestD = du; best = t; }
      } else if (du < fallbackD) { fallbackD = du; fallback = t; }
    }
    // once something valid was found one ring further out won't be closer
    if (best && r > Math.ceil(range)) break;
  }
  return best || fallback;
}

// Move until within `range` of a target entity/point. Returns true when in range.
//
// Every re-plan goes through `u.repathT`, so a unit can never call A* more than
// a couple of times per second no matter how it fails. Units that repeatedly
// fail to reach their goal back off exponentially instead of thrashing.
function approach(u, tx, ty, range, dt) {
  if (U.dist(u.x, u.y, tx, ty) <= range) {
    u.path = null; u.planFail = 0;
    return true;
  }
  u.repathT -= dt;

  const arrived = !u.path || u.pathIdx >= u.path.length;
  const targetMoved = u.goal && U.dist(u.goal.x, u.goal.y, tx, ty) > 1.5;
  // both only *shorten* the cooldown, they never bypass it
  if (arrived && u.repathT > 0.45) u.repathT = 0.45;
  if (targetMoved && u.repathT > 0.6) u.repathT = 0.6;

  if (u.repathT <= 0) {
    if (U.stats.budget <= 0) {
      u.repathT = 0.1;                 // out of planning budget this frame
    } else {
      const far = U.dist(u.x, u.y, tx, ty);
      const dest = pickApproachTile(u, tx, ty, range);
      u.goal = { x: tx, y: ty };
      // Long hauls get a bounded search: A* returns a partial path toward the
      // goal and we re-plan on arrival. That keeps big armies affordable.
      const ok = dest && issueMove(u, dest.x + 0.5, dest.y + 0.5,
        { near: 0, maxNodes: far > 25 ? 800 : 1800 });
      if (ok && u.path && u.path.length) {
        u.planFail = 0;
        u.repathT = U.clamp(far / 6, 1.3, 6) + G.rng() * 0.8;
      } else {
        // no usable path: nudge toward the goal, then back off
        u.planFail = (u.planFail || 0) + 1;
        const nx = u.x + (tx - u.x) * 0.12, ny = u.y + (ty - u.y) * 0.12;
        if (G.world.passable(Math.floor(nx), Math.floor(ny))) { u.x = nx; u.y = ny; }
        u.repathT = U.backoff(u.planFail - 1) + G.rng() * 0.4;
      }
    }
  }
  followPath(u, dt);
  return U.dist(u.x, u.y, tx, ty) <= range;
}

function separate(u) {
  if (u.def.siege) return;
  nearbyUnits(u.x, u.y, 1.0, _scratch);
  let px = 0, py = 0, n = 0;
  for (const o of _scratch) {
    if (o === u || o.dead) continue;
    const dx = u.x - o.x, dy = u.y - o.y;
    const d2 = dx * dx + dy * dy;
    if (d2 > 0.36 || d2 === 0) continue;
    const d = Math.sqrt(d2) || 0.001;
    px += (dx / d) * (0.6 - d);
    py += (dy / d) * (0.6 - d);
    n++;
  }
  if (n === 0) return;
  const nx = u.x + px * 0.6, ny = u.y + py * 0.6;
  if (G.world.passable(Math.floor(nx), Math.floor(ny))) { u.x = nx; u.y = ny; }
}
