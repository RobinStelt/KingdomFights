// ---------------------------------------------------------------------------
// entities_unit.js - the per-unit update: the order-type dispatch (move,
// attack, gather, build, repair, flee, garrison, idle) and idle auto-engage.
// ---------------------------------------------------------------------------
'use strict';

function updateUnit(u, dt) {
  if (u.dead) return;
  u.act = null;                       // re-established below if work happens
  if (u.cooldown > 0) u.cooldown -= dt;
  if (u.aggroT > 0) u.aggroT -= dt;
  const o = u.order;

  switch (o.type) {
    case 'move':
      if (!u.path && !o.started) {
        o.started = true;
        if (!issueMove(u, o.x, o.y, { near: o.near || 0 })) { u.order = { type: 'idle' }; break; }
      }
      if (followPath(u, dt) || U.dist(u.x, u.y, o.x, o.y) < 0.4) u.order = { type: 'idle' };
      break;

    case 'attackmove': {
      const enemy = findEnemyNear(u, u.def.los + 1);
      if (enemy) { u.order = { type: 'attack', target: enemy.id, tkind: enemy.kind, home: { x: o.x, y: o.y }, aggressive: true }; break; }
      if (!u.path && !o.started) {
        o.started = true;
        if (!issueMove(u, o.x, o.y, { near: 1 })) { u.order = { type: 'idle' }; break; }
      }
      if (followPath(u, dt) || U.dist(u.x, u.y, o.x, o.y) < 1.2) u.order = { type: 'idle' };
      break;
    }

    case 'attack':
      updateAttack(u, dt);
      break;

    case 'gather':
      updateGather(u, dt);
      break;

    case 'build':
      updateBuildOrder(u, dt);
      break;

    case 'repair': {
      const b = getEntity(o.target, 'building');
      if (!b || b.hp >= b.maxHp) { u.order = { type: 'idle' }; break; }
      if (edgeDistance(u, b) <= 1.5 || approach(u, b.cx, b.cy, Math.max(b.w, b.h) / 2 + 0.9, dt)) {
        u.path = null;
        b.hp = Math.min(b.maxHp, b.hp + (b.maxHp / b.def.buildTime) * 0.6 * dt);
        u.anim += dt * 6;
        u.act = 'build';
      }
      break;
    }

    case 'flee': {
      const src = o.target != null ? getEntity(o.target, o.tkind || 'unit') : null;
      if (!src || U.dist(u.x, u.y, src.x, src.y) > 9) { u.order = { type: 'idle' }; break; }
      if (!u.path) {
        const tc = nearestOwnBuilding(u, 'towncenter') || nearestOwnBuilding(u);
        if (tc) issueMove(u, tc.cx, tc.cy, { near: 2 });
        else {
          const ax = u.x + (u.x - src.x), ay = u.y + (u.y - src.y);
          issueMove(u, U.clamp(ax, 1, G.world.w - 2), U.clamp(ay, 1, G.world.h - 2), { near: 1 });
        }
      }
      followPath(u, dt);
      break;
    }

    // A free resident sent to staff a workshop: walk to the door and stand
    // there. Production itself is untouched -- `production.js` already
    // scales output by `b.workers / def.workers`; this is what makes that
    // number a person instead of a slider.
    case 'work': {
      const b = getEntity(o.target, 'building');
      if (!b || !b.def.workers) { u.order = { type: 'idle' }; break; }
      if (approach(u, b.cx, b.cy, Math.max(b.w, b.h) / 2 + 0.6, dt)) {
        u.path = null;
        u.facing = Math.atan2(b.cy - u.y, b.cx - u.x);
        u.act = 'work';
      }
      break;
    }

    case 'garrison': {
      const b = getEntity(o.target, 'building');
      if (!b || !b.def.garrison) { u.order = { type: 'idle' }; break; }
      if (edgeDistance(u, b) <= 1.4 || approach(u, b.cx, b.cy, Math.max(b.w, b.h) / 2 + 0.7, dt)) {
        if (b.garrison.length < b.def.garrison) {
          b.garrison.push(u);
          u.garrisoned = b.id;
          u.dead = true;               // removed from the field, kept in b.garrison
          G.dirtySelection = true;
        }
        u.order = { type: 'idle' };
      }
      break;
    }

    case 'idle':
    default:
      // military auto-engage
      // a passive player's units hold their fire unless ordered (see ai.js)
      if (u.def.atk > 0 && u.type !== 'villager' && !u.def.siege
          && !G.players[u.owner].passive) {
        const enemy = findEnemyNear(u, u.def.los);
        if (enemy && enemy.kind === 'unit') { u.order = { type: 'attack', target: enemy.id, tkind: 'unit' }; }
      } else if (u.type === 'villager' && u.aggroT > 0 && u.lastAttacker && !u.lastAttacker.dead) {
        u.order = { type: 'flee', target: u.lastAttacker.id, tkind: 'unit' };
      } else if (u.freeResident) {
        idleWander(u, dt);
      }
      break;
  }
  separate(u);
}

// Unassigned residents loiter near home instead of standing like a post --
// a short walk to a random nearby point, a pause, then another. Order stays
// 'idle' throughout (only `u.path` moves them) so a wandering resident still
// reads as idle everywhere else -- recomputePop's free-resident exemption in
// particular, which would otherwise flicker every time someone took a stroll.
function idleWander(u, dt) {
  if (u.path) { followPath(u, dt); return; }
  u.wanderT -= dt;
  if (u.wanderT > 0) return;
  u.wanderT = 5 + G.rng() * 8;
  // Pick a random building of the player's own, not always the town centre --
  // a crowd of forty pinned to one door is exactly the traffic jam this was
  // meant to avoid. Ranging further out (3-12 tiles) than a house's own
  // footprint spreads people across the whole town instead of stacking them
  // on its threshold; `separate()` (see updateUnit) still nudges anyone who
  // ends up shoulder to shoulder apart.
  const mine = [];
  for (const b of G.buildings) {
    if (!b.dead && b.complete && b.owner === u.owner && !b.def.walkable) mine.push(b);
  }
  const home = mine.length ? mine[Math.floor(G.rng() * mine.length)]
    : (nearestOwnBuilding(u, 'towncenter') || nearestOwnBuilding(u));
  if (!home) return;
  const ang = G.rng() * Math.PI * 2, r = 3 + G.rng() * 9;
  issueMove(u, home.cx + Math.cos(ang) * r, home.cy + Math.sin(ang) * r, { near: 0.3 });
}

function nearestOwnBuilding(u, type) {
  let best = null, bd = Infinity;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== u.owner || !b.complete) continue;
    if (type && b.type !== type) continue;
    const d = edgeDistance(u, b);
    if (d < bd) { bd = d; best = b; }
  }
  return best;
}
