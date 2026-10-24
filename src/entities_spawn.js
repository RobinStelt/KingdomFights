// ---------------------------------------------------------------------------
// entities_spawn.js - creating units and buildings, tearing a building down,
// picking where a trained unit steps out to, and rally points: a standing
// order that makes every unit born at a building immediately useful.
// ---------------------------------------------------------------------------
'use strict';

function spawnUnit(type, owner, x, y) {
  const def = UNITS[type];
  const p = G.players[owner];
  const u = {
    id: G.nextId++, kind: 'unit', type, def, owner,
    x, y, hp: def.hp + (type === 'villager' ? p.bonus.villagerHp : 0),
    maxHp: def.hp + (type === 'villager' ? p.bonus.villagerHp : 0),
    dead: false,
    order: { type: 'idle' },
    path: null, pathIdx: 0, repathT: 0,
    cooldown: 0, carrying: null, gatherType: null,
    facing: 0, anim: 0, stuck: 0,
    lastAttacker: null, aggroT: 0,
    // A "free resident" is population growth made flesh (see spawnResidents in
    // production.js): it never cost a training order, so it stays outside the
    // popCap accounting until it takes a job -- see recomputePop.
    freeResident: false, wanderT: 0,
  };
  G.units.push(u);
  G.unitById.set(u.id, u);
  return u;
}

function spawnBuilding(type, owner, tx, ty, complete) {
  const def = BUILDINGS[type];
  const b = {
    id: G.nextId++, kind: 'building', type, def, owner,
    x: tx, y: ty, w: def.w, h: def.h,
    cx: tx + def.w / 2, cy: ty + def.h / 2,
    hp: complete ? def.hp : Math.max(1, Math.floor(def.hp * 0.05)),
    maxHp: def.hp,
    complete: !!complete, buildProgress: complete ? 1 : 0,
    dead: false, queue: [], trainT: 0, research: null,
    rally: null, garrison: [], cooldown: 0, workers: 0, workerIds: [],
    food: def.farm ? def.farmFood : 0,
    smoke: 0,
  };
  G.buildings.push(b);
  G.buildingById.set(b.id, b);
  if (!def.walkable) {
    G.world.setBlocked(tx, ty, def.w, def.h, 1);
    evictUnitsFromArea(tx, ty, def.w, def.h);
  }
  G.world.setBuildingRef(tx, ty, def.w, def.h, b.id);
  recomputePop(G.players[owner]);
  if (complete) autoStaff(b);
  return b;
}

// Turns one unit of housing headroom (`p.residentsReady`, kept current in
// production.js) into an actual body standing at the town centre. Player-
// initiated only (CMD.SPAWN_RESIDENT) -- population growth by itself just
// raises the ceiling, it never puts anyone on the map on its own.
function spawnResident(p) {
  if ((p.residentsReady || 0) <= 0) return null;
  const tc = G.buildings.find((b) => !b.dead && b.complete && b.owner === p.id && b.type === 'towncenter')
          || G.buildings.find((b) => !b.dead && b.complete && b.owner === p.id && b.def.pop);
  if (!tc) return null;
  const spot = spawnPointFor(tc);
  const nu = spawnUnit('villager', p.id, spot.x, spot.y);
  nu.freeResident = true;
  // Decremented here, not just left for the next economy tick to recompute --
  // a caller that spawns several in a row (the AI drains its headroom in one
  // think) has to see the count drop immediately or it never stops.
  p.residentsReady = Math.max(0, (p.residentsReady || 0) - 1);
  return nu;
}

function removeBuilding(b) {
  b.dead = true;
  if (!b.def.walkable) G.world.setBlocked(b.x, b.y, b.w, b.h, 0);
  G.world.setBuildingRef(b.x, b.y, b.w, b.h, -1);
  // eject garrison
  for (const u of b.garrison) {
    const t = G.world.findFreeTile(b.cx, b.cy, 8);
    if (t) { u.x = t.x + 0.5; u.y = t.y + 0.5; u.dead = false; u.garrisoned = null; G.units.push(u); }
  }
  b.garrison.length = 0;
  recomputePop(G.players[b.owner]);
}

function nodeAtTile(x, y) {
  if (!G.world.inBounds(x, y)) return null;
  const id = G.world.nodeAt[G.world.i(x, y)];
  if (id < 0) return null;
  const n = G.nodes[id];
  return n && !n.dead ? n : null;
}

// A rally point is a standing order, not just a destination: drop it on a
// forest and every villager that leaves the town centre starts chopping, drop
// it on a building site and they join the crew. That way a new worker is
// already useful the moment it appears.
function applyRally(nu, b) {
  const r = b.rally;
  if (!r) {
    if (nu.type === 'villager') {
      const n = findNearestNode(nu.x, nu.y, 'meat', 16) || findNearestNode(nu.x, nu.y, 'wood', 20);
      if (n) orderGather(nu, n);
    }
    return;
  }

  // an explicit target beats the bare coordinates
  if (r.k === 'n' && nu.type === 'villager') {
    const n = G.nodes[r.id];
    if (n && !n.dead) { orderGather(nu, n); return; }
    // the deposit is gone: fall back to the nearest of the same kind
    const alt = r.res ? findNearestNode(r.x, r.y, r.res, 24) : null;
    if (alt) { orderGather(nu, alt); return; }
  }
  if (r.k === 'b') {
    const tb = G.buildingById.get(r.id);
    if (tb && !tb.dead && tb.owner === nu.owner) {
      if (!tb.complete && nu.type === 'villager') {
        nu.order = { type: 'build', target: tb.id }; nu.path = null; return;
      }
      if (tb.hp < tb.maxHp && nu.type === 'villager') {
        nu.order = { type: 'repair', target: tb.id }; nu.path = null; return;
      }
      if (tb.def.garrison && tb.garrison.length < tb.def.garrison && nu.type !== 'villager') {
        nu.order = { type: 'garrison', target: tb.id }; nu.path = null; return;
      }
    }
  }

  // plain ground: villagers still look for work nearby rather than idling
  if (nu.type === 'villager') {
    const n = nodeAtTile(Math.floor(r.x), Math.floor(r.y))
           || findNearestNode(r.x, r.y, 'wood', 6);
    if (n) { orderGather(nu, n); return; }
  }
  nu.order = { type: 'move', x: r.x, y: r.y };
  nu.path = null;
}

function spawnPointFor(b) {
  const t = G.world.findFreeTile(b.x + b.w / 2, b.y + b.h + 0.5, 10)
         || G.world.findFreeTile(b.x - 1, b.y + b.h / 2, 10);
  if (t) return { x: t.x + 0.5, y: t.y + 0.5 };
  return { x: b.cx, y: b.cy + b.h / 2 + 0.5 };
}
