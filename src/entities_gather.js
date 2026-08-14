// ---------------------------------------------------------------------------
// entities_gather.js - gathering: finding a dropoff/node/farm, the gather
// order itself, and the per-tick logic that fills a villager's carry and
// empties the resource node (or farm) it stands on.
// ---------------------------------------------------------------------------
'use strict';

function findDropoff(u, res) {
  let best = null, bestD = Infinity;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== u.owner || !b.complete) continue;
    // any storage building accepts everything; a few extraction huts accept
    // just the good they are built for
    const dl = b.def.dropoff;
    if (!(b.def.storage > 0) && !(dl && dl.indexOf(res) >= 0)) continue;
    const d = edgeDistance(u, b);
    if (d < bestD) { bestD = d; best = b; }
  }
  return best;
}

function findNearestNode(x, y, res, maxD, ownerHint) {
  let best = null, bestD = maxD || 22;
  for (const n of G.nodes) {
    if (n.dead || n.res !== res) continue;
    const d = U.dist(x, y, n.x + 0.5, n.y + 0.5);
    if (d < bestD) { bestD = d; best = n; }
  }
  return best;
}

function findFreeFarm(u) {
  let best = null, bestD = 30;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== u.owner || !b.def.farm || !b.complete) continue;
    if (b.food <= 0) continue;
    if (b.worker && b.worker !== u.id && getEntity(b.worker, 'unit')) continue;
    const d = edgeDistance(u, b);
    if (d < bestD) { bestD = d; best = b; }
  }
  return best;
}

function gatherRateFor(u, srcType) {
  const base = RESOURCE_NODES[srcType] ? RESOURCE_NODES[srcType].gather : 0.35;
  const p = G.players[u.owner];
  return base * (1 + p.bonus.gatherRate) * (p.ecoMul || 1);
}

function orderGather(u, target) {
  // target: node object or farm building
  if (target.kind === 'building') {
    u.order = { type: 'gather', farm: target.id };
    u.gatherType = 'food';
  } else {
    u.order = { type: 'gather', node: target.id };
    u.gatherType = target.res;
  }
  u.path = null;
}

function updateGather(u, dt) {
  const o = u.order;
  // ---- deliver a full load first ----
  if (u.carrying && u.carrying.amount >= CARRY_CAP) {
    const drop = u.dropId ? getEntity(u.dropId, 'building') : null;
    const d = drop && drop.complete ? drop : findDropoff(u, u.carrying.res);
    if (!d) { u.carrying = null; return; }
    u.dropId = d.id;
    if (edgeDistance(u, d) <= 1.4 || approach(u, d.cx, d.cy, Math.max(d.w, d.h) / 2 + 0.6, dt)) {
      u.path = null;
      const p = G.players[u.owner];
      const got = addStock(p, u.carrying.res, u.carrying.amount);
      p.stats.gathered[u.carrying.res] += got;
      addEffect('float', u.x, u.y, 1.1, resColor(u.carrying.res), { text: '+' + Math.floor(u.carrying.amount) });
      u.carrying = null;
      u.dropId = null;
    }
    return;
  }

  // ---- farm ----
  if (o.farm != null) {
    const f = getEntity(o.farm, 'building');
    if (!f || f.food <= 0) {
      const alt = findFreeFarm(u);
      if (alt) { o.farm = alt.id; return; }
      // auto-rebuild a farm if we can afford it
      const p = G.players[u.owner];
      if (canAfford(p, BUILDINGS.farm.cost) && hasBuilding(u.owner, 'mill')) {
        const spot = findBuildSpot(u.owner, u.x, u.y, 'farm', 6);
        if (spot) { pay(p, BUILDINGS.farm.cost); const nb = spawnBuilding('farm', u.owner, spot.x, spot.y, false); u.order = { type: 'build', target: nb.id, thenFarm: true }; return; }
      }
      u.order = { type: 'idle' };
      return;
    }
    f.worker = u.id;
    if (approach(u, f.cx, f.cy, 1.3, dt)) {
      u.act = 'farm';
      const amt = Math.min(0.45 * dt, f.food, CARRY_CAP - (u.carrying ? u.carrying.amount : 0));
      f.food -= amt;
      if (!u.carrying) u.carrying = { res: 'food', amount: 0 };
      u.carrying.amount += amt;
      u.anim += dt * 5;
    }
    return;
  }

  // ---- resource node ----
  let n = o.node != null ? G.nodes[o.node] : null;
  if (!n || n.dead) {
    const res = u.gatherType || 'food';
    const alt = findNearestNode(u.x, u.y, res, 14);
    if (alt) { o.node = alt.id; n = alt; }
    else if (res === 'food') {
      const f = findFreeFarm(u);
      if (f) { u.order = { type: 'gather', farm: f.id }; return; }
      u.order = { type: 'idle' }; return;
    } else { u.order = { type: 'idle' }; return; }
  }

  const reach = RESOURCE_NODES[n.type].blocks ? 1.25 : 0.9;
  if (approach(u, n.x + 0.5, n.y + 0.5, reach, dt)) {
    u.facing = Math.atan2(n.y + 0.5 - u.y, n.x + 0.5 - u.x);
    // what the renderer should animate; derived state, not part of the hash
    u.act = ACT_BY_NODE[n.type] || 'forage';
    const rate = gatherRateFor(u, n.type);
    const amt = Math.min(rate * dt, n.amount, CARRY_CAP - (u.carrying ? u.carrying.amount : 0));
    n.amount -= amt;
    if (!u.carrying) u.carrying = { res: n.res, amount: 0 };
    u.carrying.amount += amt;
    u.anim += dt * 5;
    if (n.amount <= 0.01) killNode(n);
  }
}

function killNode(n) {
  n.dead = true;
  const k = G.world.i(n.x, n.y);
  if (G.world.nodeAt[k] === n.id) G.world.nodeAt[k] = -1;
  if (RESOURCE_NODES[n.type].blocks) G.world.blocked[k] = 0;
}
