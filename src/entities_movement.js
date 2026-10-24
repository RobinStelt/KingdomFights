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

// ---------------------------------------------------------------------------
// Anti-stuck: two failure modes the pathfinder cannot argue its way out of.
//   * A building went up on top of a standing unit, so its own tile is solid
//     now and every step it tries is a step into a wall.
//   * The goal (or the unit) is walled in, so A* keeps failing and the unit
//     paces on the spot forever.
// Both end the same way: put the unit on the nearest free tile.
// ---------------------------------------------------------------------------
const STALL_REPLAN_T = 3;      // no progress for this long -> force a re-plan
const STALL_PORT_T = 9;        // still nothing -> move the body

function teleportFree(u, x, y, maxR) {
  const t = G.world.findFreeTile(x, y, maxR || 10);
  if (!t) return false;
  u.x = t.x + 0.5; u.y = t.y + 0.5;
  u.path = null; u.pathIdx = 0; u.repathT = 0;
  u.stuck = 0; u.planFail = 0; u.stallT = 0;
  u.lastPx = u.x; u.lastPy = u.y;
  return true;
}

// Where is this unit trying to get to? `approach` keeps u.goal current for
// every order that uses it (gather, build, repair, attack, work); plain move
// orders carry their destination on the order itself.
function orderTarget(u) {
  const o = u.order;
  if (o && o.x !== undefined && o.y !== undefined) return { x: o.x, y: o.y };
  return u.goal || null;
}

function unstick(u, dt) {
  if (u.def.ship) return;                     // water is "impassable" for these
  if (!G.world.passable(Math.floor(u.x), Math.floor(u.y))) {
    teleportFree(u, u.x, u.y, 12);
    return;
  }
  const o = u.order;
  // Standing still is the correct behaviour while working or idling -- but an
  // idle villager on his way to the village square is walking, and a walker
  // can jam. A crowd pressed against the town centre wall separates exactly
  // as hard as it walks, so the man in the middle steps forward 0.05 tiles a
  // tick and is pushed back 0.05, for ever. Without this he never arrives.
  if (!o || (o.type === 'idle' && !u.path) || u.act) {
    u.stallT = 0; u.lastPx = u.x; u.lastPy = u.y;
    return;
  }
  if (u.lastPx === undefined) { u.lastPx = u.x; u.lastPy = u.y; }
  if (U.dist(u.x, u.y, u.lastPx, u.lastPy) > 0.35) {
    u.lastPx = u.x; u.lastPy = u.y; u.stallT = 0;
    return;
  }
  u.stallT = (u.stallT || 0) + dt;
  if (u.stallT > STALL_PORT_T) {
    u.stallT = 0;
    const g = orderTarget(u);
    if (!g) { u.order = { type: 'idle' }; u.path = null; return; }
    const d = U.dist(u.x, u.y, g.x, g.y);
    if (d <= 12) {
      // close by and still unreachable: step over whatever is in the way
      if (!teleportFree(u, g.x, g.y, 8)) { u.order = { type: 'idle' }; u.path = null; }
    } else {
      // far away: don't hand out free travel, just move a few tiles along the
      // line to the goal, which is enough to leave a pocket. Repeats until a
      // path finally plans.
      const nx = u.x + (g.x - u.x) / d * 3, ny = u.y + (g.y - u.y) / d * 3;
      teleportFree(u, nx, ny, 6);
    }
  } else if (u.stallT > STALL_REPLAN_T && u.repathT > 0.2) {
    u.path = null; u.pathIdx = 0; u.repathT = 0;   // plan again right now
  }
}
