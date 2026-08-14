// ---------------------------------------------------------------------------
// entities.js - units, buildings, players, combat, gathering
// Operates on the global game state object `G` created in game.js
// ---------------------------------------------------------------------------
'use strict';

const CARRY_CAP = 10;

// Which work animation a resource type implies. Purely presentational: the
// renderer reads `unit.act`, the simulation never branches on it.
const ACT_BY_NODE = {
  tree: 'chop', gold: 'mine', stone: 'mine',
  berry: 'forage', sheep: 'hunt', boar: 'hunt', deer: 'hunt', hare: 'hunt',
};

// ---------------------------------------------------------------------------
// Player
// ---------------------------------------------------------------------------
// Starting goods: enough to put up a storehouse and a couple of huts, not
// enough to skip the stone age.
const START_RES = { wood: 320, stone: 160, meat: 220, herbs: 60, clay: 40, coins: 250 };

function makePlayer(id, name, color, isHuman) {
  // 1 for a human; AI difficulties scale this down as their handicap
  const res = {};
  for (const r of RES) res[r] = START_RES[r] || 0;
  const bonus = {};
  for (const k of BONUS_KEYS) bonus[k] = 0;
  const gathered = {};
  for (const r of RES) gathered[r] = 0;

  return {
    id, name, color, isHuman,
    res, bonus, ecoMul: 1,
    age: 0,
    advancing: false,
    pop: 0, popCap: 0, popMax: 300,
    residents: 0, residentsReady: 0, workersFree: 0, workersUsed: 0, storeCount: 0,
    popByClass: {}, satisfaction: 1, happiness: 50, needState: {},
    techs: {},
    fog: null,
    defeated: false,
    stats: { gathered, produced: {}, killed: 0, lost: 0, built: 0 },
  };
}

// Costs are sparse objects, so iterate the cost rather than all 40 resources.
function canAfford(p, cost) {
  if (!cost) return true;
  for (const r in cost) if (cost[r] > p.res[r]) return false;
  return true;
}
function pay(p, cost) {
  if (!cost) return;
  for (const r in cost) p.res[r] -= cost[r];
}
function refund(p, cost) {
  if (!cost) return;
  for (const r in cost) p.res[r] += cost[r];
}
function missingFor(p, cost) {
  const out = [];
  if (!cost) return out;
  for (const r in cost) if (cost[r] > p.res[r]) out.push(RESOURCES[r].name);
  return out;
}
function costStr(cost) {
  if (!cost) return '';
  return RES.filter((r) => cost[r]).map((r) => `${cost[r]} ${r}`).join(', ');
}

// ---------------------------------------------------------------------------
// Spawning
// ---------------------------------------------------------------------------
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
  if (!def.walkable) G.world.setBlocked(tx, ty, def.w, def.h, 1);
  G.world.setBuildingRef(tx, ty, def.w, def.h, b.id);
  recomputePop(G.players[owner]);
  if (complete) autoStaff(b);
  return b;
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

// There is exactly one population. The same people who live in your houses
// staff the workshops and fill the ranks of the army -- a soldier is someone
// who is not manning the bakery. `popCap` is how many people you have room
// for, `pop` is how many are spoken for.
function recomputePop(p) {
  let cap = 0, assigned = 0;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== p.id || !b.complete) continue;
    cap += b.def.pop || 0;
    assigned += b.workers || 0;
  }
  p.popCap = Math.min(cap, p.popMax);
  p.workersUsed = assigned;
  let unitPop = 0;
  for (const u of G.units) {
    if (u.dead || u.owner !== p.id) continue;
    // Free residents are the workersFree pool made visible on the map: idling
    // or staffing a workshop (already counted above via `assigned`/
    // workersUsed) costs nothing extra here, or the same body would be
    // subtracted from residents twice. The moment a player sends one off to
    // gather, build or fight, it counts like any other unit -- it has taken
    // a real job, not just lived in a house.
    if (u.freeResident && u.order && (u.order.type === 'idle' || u.order.type === 'work')) continue;
    unitPop += u.def.pop || 1;
  }
  for (const b of G.buildings) {
    if (b.dead || b.owner !== p.id) continue;
    for (const g of b.garrison) unitPop += g.def.pop || 1;
    for (const q of b.queue) unitPop += UNITS[q.type] ? (UNITS[q.type].pop || 1) : 0;
  }
  p.unitPop = unitPop;
  p.pop = unitPop + (p.workersUsed || 0);
  p.workersFree = Math.max(0, Math.floor(p.residents || 0) - p.pop);
}

// ---------------------------------------------------------------------------
// Manual staffing. People are a single pool, so putting someone in a workshop
// takes them out of the army -- which means the player has to be able to see
// the trade-off and change their mind.
// ---------------------------------------------------------------------------
function freePopulation(p) {
  return Math.max(0, Math.floor(p.residents || 0) - (p.unitPop || 0) - (p.workersUsed || 0));
}

// Drops any id that no longer belongs here -- the worker died, was pulled
// off the job by a direct player order, or was garrisoned. Self-healing
// rather than trusted, so nothing else has to remember to keep it in sync.
function syncWorkerIds(b) {
  if (!b.workerIds) { b.workerIds = []; }
  else {
    b.workerIds = b.workerIds.filter((id) => {
      const u = G.unitById.get(id);
      return u && !u.dead && u.order && u.order.type === 'work' && u.order.target === b.id;
    });
  }
  b.workers = b.workerIds.length;
}

// Idle free residents nearest the building, closest first -- a new hire
// walks in from wherever they were loitering, not from across the map.
function idleResidentsNear(b, need) {
  if (need <= 0) return [];
  const cands = [];
  for (const u of G.units) {
    if (u.dead || u.owner !== b.owner || !u.freeResident) continue;
    if (!u.order || u.order.type !== 'idle') continue;
    cands.push(u);
  }
  cands.sort((a, c) => edgeDistance(a, b) - edgeDistance(c, b));
  return cands.slice(0, need);
}

function releaseWorker(b) {
  const id = b.workerIds.pop();
  const u = id != null ? G.unitById.get(id) : null;
  if (u && !u.dead) { u.order = { type: 'idle' }; u.path = null; }
  b.workers = b.workerIds.length;
}

// Staffing a workshop now means walking real people over: `n` picks idle
// free residents and sends them to the building (order 'work'), or sends
// people home again (back to 'idle') when the count drops. `b.workers`
// stays a derived count of `b.workerIds` for every caller that just wants
// the number (UI, production speed, AI).
function setWorkers(b, n) {
  const def = b.def;
  if (!def.workers) return 0;
  const p = G.players[b.owner];
  syncWorkerIds(b);
  const cur = b.workerIds.length;
  const want = U.clamp(Math.round(n), 0, def.workers);
  if (want > cur) {
    const room = Math.min(want - cur, freePopulation(p));
    for (const u of idleResidentsNear(b, room)) {
      u.order = { type: 'work', target: b.id };
      u.path = null;
      b.workerIds.push(u.id);
    }
  } else if (want < cur) {
    let drop = cur - want;
    while (drop-- > 0) releaseWorker(b);
  }
  b.workers = b.workerIds.length;
  recomputePop(p);
  G.dirtySelection = true;
  return b.workers;
}

// Newly finished workshops hire whoever is spare, so the common case needs no
// clicking; the player only intervenes when people get scarce.
function autoStaff(b) {
  if (!b.def.workers) return;
  setWorkers(b, b.def.workers);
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

// ---------------------------------------------------------------------------
// Stats with player bonuses applied
// ---------------------------------------------------------------------------
function atkOf(e) {
  const p = G.players[e.owner];
  const d = e.def;
  let a = d.atk || 0;
  if (e.kind === 'unit' && d.atk) a += d.ranged ? p.bonus.rangedAtk : p.bonus.meleeAtk;
  return a;
}
function rangeOf(e) {
  const d = e.def;
  let r = d.range || 0;
  if (d.ranged && e.kind === 'unit') r += G.players[e.owner].bonus.rangedRange;
  return r;
}
function armorOf(e, pierce) {
  const p = G.players[e.owner];
  const d = e.def;
  if (e.kind === 'building') return pierce ? (d.parmor || 0) : (d.armor || 0);
  let v = pierce ? (d.parmor || 0) : (d.armor || 0);
  if (e.type === 'villager') { if (pierce) v += p.bonus.villagerParmor; }
  else v += pierce ? p.bonus.pierceArmor : p.bonus.meleeArmor;
  return v;
}
function speedOf(u) {
  let s = u.def.speed;
  if (u.type === 'villager') s += G.players[u.owner].bonus.villagerSpeed;
  return s;
}

function classesOf(e) {
  const out = [];
  if (e.kind === 'building') { out.push('building'); return out; }
  const d = e.def;
  if (d.cavalry) out.push('cavalry');
  if (d.siege) out.push('siege');
  if (d.ranged && !d.siege) out.push('archerLine');
  return out;
}

function damageOf(attacker, target) {
  const d = attacker.def;
  let dmg = atkOf(attacker);
  if (d.bonusVs) {
    for (const cls of classesOf(target)) if (d.bonusVs[cls]) dmg += d.bonusVs[cls];
  }
  const pierce = !!d.ranged;
  dmg -= armorOf(target, pierce);
  return Math.max(1, dmg);
}

function applyDamage(target, dmg, attacker) {
  if (target.dead) return;
  target.hp -= dmg;
  if (target.kind === 'unit') {
    target.lastAttacker = attacker || null;
    target.aggroT = 4;
    // idle villagers/soldiers being hit will retaliate or flee
    if (target.order.type === 'idle' && attacker && !target.def.siege) {
      target.order = { type: target.type === 'villager' ? 'flee' : 'attack', target: attacker.id, tkind: attacker.kind };
    }
  }
  if (target.hp <= 0) killEntity(target, attacker);
}

function killEntity(e, killer) {
  if (e.dead) return;
  if (e.kind === 'unit') {
    e.dead = true;
    G.players[e.owner].stats.lost++;
    if (killer) G.players[killer.owner].stats.killed++;
    addEffect('corpse', e.x, e.y, 6, G.players[e.owner].color);
    recomputePop(G.players[e.owner]);
  } else {
    addEffect('rubble', e.cx, e.cy, 10, '#555');
    removeBuilding(e);
  }
  G.dirtySelection = true;
}

function addEffect(type, x, y, life, color, extra) {
  G.effects.push(Object.assign({ type, x, y, life, maxLife: life, color }, extra || {}));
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

// ---------------------------------------------------------------------------
// Movement
// ---------------------------------------------------------------------------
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
// Gathering
// ---------------------------------------------------------------------------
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

function resColor(r) {
  return r === 'food' ? '#e05c5c' : r === 'wood' ? '#8b5a2b' : r === 'gold' ? '#f0c040' : '#c9c9d1';
}

// ---------------------------------------------------------------------------
// Building construction
// ---------------------------------------------------------------------------
function hasBuilding(owner, type) {
  for (const b of G.buildings) if (!b.dead && b.owner === owner && b.type === type && b.complete) return true;
  return false;
}

function findBuildSpot(owner, x, y, type, maxR) {
  const def = BUILDINGS[type];
  x = Math.floor(x); y = Math.floor(y);
  for (let r = 1; r <= (maxR || 10); r++) {
    const ring = U.ringTiles(x, y, 1, 1, r);
    // shuffle-ish scan so buildings don't line up in one direction
    for (let i = 0; i < ring.length; i++) {
      const t = ring[(i * 7) % ring.length];
      if (G.world.canPlace(t.x, t.y, def.w, def.h, def) && areaClearOfUnits(t.x, t.y, def.w, def.h)
          && siteOkAt(type, t.x, t.y)) {
        return { x: t.x, y: t.y };
      }
    }
  }
  return null;
}

function areaClearOfUnits(x, y, w, h) {
  nearbyUnits(x + w / 2, y + h / 2, Math.max(w, h) + 1, _scratch);
  for (const u of _scratch) {
    if (u.dead) continue;
    if (u.x >= x - 0.2 && u.x <= x + w + 0.2 && u.y >= y - 0.2 && u.y <= y + h + 0.2) return false;
  }
  return true;
}

function updateBuildOrder(u, dt) {
  const b = getEntity(u.order.target, 'building');
  if (!b) { u.order = { type: 'idle' }; return; }
  if (b.complete) {
    if (u.order.thenFarm && b.def.farm) { orderGather(u, b); return; }
    // after building a dropoff, start gathering the matching resource
    autoTaskAfterBuild(u, b);
    return;
  }
  // Path towards the centre (a stable goal) but start work as soon as we are
  // beside the footprint. Measuring the reach from the centre left only ~0.9
  // tiles of slack on a small building, which is far less than the pathfinder
  // can reliably deliver in a crowded town -- builders then stood two tiles
  // away re-planning forever and the site never advanced.
  const reach = Math.max(b.w, b.h) / 2 + 0.9;
  const atSite = edgeDistance(u, b) <= 1.5;
  if (atSite || approach(u, b.cx, b.cy, reach, dt)) {
    u.path = null;
    u.facing = Math.atan2(b.cy - u.y, b.cx - u.x);
    u.anim += dt * 6;
    u.act = 'build';
    const speed = 1 / b.def.buildTime;
    // multiple builders speed it up with diminishing returns (approx. AoE rule)
    b.buildProgress = Math.min(1, b.buildProgress + speed * dt * 1.0);
    b.hp = Math.max(b.hp, Math.floor(b.maxHp * (0.05 + 0.95 * b.buildProgress)));
    b.smoke = 0.3;
    if (b.buildProgress >= 1) {
      b.complete = true;
      b.hp = b.maxHp;
      G.players[b.owner].stats.built++;
      recomputePop(G.players[b.owner]);
      autoStaff(b);
      if (b.owner === G.humanId) G.toast(`${b.def.name} fertiggestellt`);
      if (u.order.thenFarm && b.def.farm) { orderGather(u, b); return; }
      autoTaskAfterBuild(u, b);
    }
  }
}

function autoTaskAfterBuild(u, b) {
  const dl = b.def.dropoff;
  if (b.def.farm) { orderGather(u, b); return; }
  if (dl && dl.length) {
    const res = dl.length === 1 ? dl[0] : 'gold';
    const n = findNearestNode(b.cx, b.cy, res, 12);
    if (n) { orderGather(u, n); return; }
  }
  u.order = { type: 'idle' };
}

// ---------------------------------------------------------------------------
// Combat
// ---------------------------------------------------------------------------
function updateAttack(u, dt) {
  const o = u.order;
  const t = getEntity(o.target, o.tkind);
  if (!t) {
    // pick the next nearby enemy so a fight doesn't stop after one kill
    const nxt = findEnemyNear(u, 7);
    if (nxt && u.def.atk) { o.target = nxt.id; o.tkind = nxt.kind; return; }
    u.order = { type: 'idle' };
    return;
  }
  const rng = rangeOf(u) + (t.kind === 'building' ? 0.4 : 0);
  const d = edgeDistance(u, t);
  if (d > rng) {
    const c = entityCenter(t);
    approach(u, c.x, c.y, Math.max(0.5, rng * 0.9), dt);
    return;
  }
  u.path = null;
  const c = entityCenter(t);
  u.facing = Math.atan2(c.y - u.y, c.x - u.x);
  u.cooldown -= dt;
  if (u.cooldown <= 0) {
    u.cooldown = u.def.rate;
    if (u.def.ranged) {
      fireProjectile(u, t);
    } else {
      applyDamage(t, damageOf(u, t), u);
      addEffect('hit', c.x, c.y, 0.25, '#fff');
    }
  }
}

function fireProjectile(src, target) {
  const c = entityCenter(target);
  G.projectiles.push({
    x: src.x, y: src.y, tx: c.x, ty: c.y,
    targetId: target.id, tkind: target.kind, owner: src.owner,
    dmg: damageOf(src, target), splash: src.def.splash || 0,
    speed: src.def.siege ? 6 : 9, t: 0, srcDef: src.def, srcOwner: src.owner,
    total: U.dist(src.x, src.y, c.x, c.y) / (src.def.siege ? 6 : 9),
  });
}

function updateProjectiles(dt) {
  const arr = G.projectiles;
  for (let i = arr.length - 1; i >= 0; i--) {
    const p = arr[i];
    p.t += dt;
    const tgt = getEntity(p.targetId, p.tkind);
    if (tgt) { const c = entityCenter(tgt); p.tx = c.x; p.ty = c.y; }
    if (p.t >= p.total) {
      if (p.splash > 0) {
        nearbyUnits(p.tx, p.ty, p.splash + 1, _scratch);
        for (const o of _scratch) {
          if (o.dead) continue;
          if (U.dist(o.x, o.y, p.tx, p.ty) <= p.splash) {
            applyDamage(o, Math.max(1, Math.floor(p.dmg * 0.7)), { owner: p.owner, def: p.srcDef, kind: 'unit' });
          }
        }
        addEffect('boom', p.tx, p.ty, 0.4, '#ffb347');
      }
      if (tgt) applyDamage(tgt, p.dmg, { owner: p.owner, def: p.srcDef, kind: 'unit' });
      arr.splice(i, 1);
    }
  }
}

// ---------------------------------------------------------------------------
// Unit update
// ---------------------------------------------------------------------------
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

// ---------------------------------------------------------------------------
// Building update: training queue, research, tower fire
// ---------------------------------------------------------------------------
function updateBuilding(b, dt) {
  if (b.dead) return;
  if (!b.complete) {
    // how long this site has gone without progress -- an unreachable site
    // would otherwise block the build queue forever
    const prev = b._lastProg === undefined ? -1 : b._lastProg;
    if (b.buildProgress > prev + 0.0001) { b.stallT = 0; b._lastProg = b.buildProgress; }
    else b.stallT = (b.stallT || 0) + dt;
    return;
  }
  const p = G.players[b.owner];

  // training
  if (b.queue.length > 0) {
    const job = b.queue[0];
    if (job.kind === 'unit') {
      if (p.pop < p.popCap || true) {           // pop already reserved on queue
        job.t += dt;
        if (job.t >= job.total) {
          b.queue.shift();
          const spot = spawnPointFor(b);
          const nu = spawnUnit(job.type, b.owner, spot.x, spot.y);
          applyRally(nu, b);
          recomputePop(p);
        }
      }
    } else if (job.kind === 'tech') {
      job.t += dt;
      if (job.t >= job.total) { b.queue.shift(); applyTech(p, job.type); }
    } else if (job.kind === 'age') {
      job.t += dt;
      if (job.t >= job.total) {
        b.queue.shift();
        p.age = job.age;
        p.advancing = false;
        if (b.owner === G.humanId) G.toast(`${AGES[p.age].name} erreicht!`);
        else G.toast(`${p.name} erreicht ${AGES[p.age].name}`, true);
      }
    }
  }

  // defensive fire
  const def = b.def;
  if (def.atk && def.range) {
    const needsGarr = def.needsGarrisonToShoot && b.garrison.length === 0;
    if (!needsGarr) {
      b.cooldown -= dt;
      if (b.cooldown <= 0) {
        const t = findEnemyForBuilding(b, def.range);
        if (t) {
          b.cooldown = def.rate;
          const arrows = 1 + Math.min(b.garrison.length, b.type === 'castle' ? 5 : 3);
          for (let i = 0; i < arrows; i++) {
            const c = entityCenter(t);
            G.projectiles.push({
              x: b.cx, y: b.cy - 0.5, tx: c.x, ty: c.y,
              targetId: t.id, tkind: t.kind, owner: b.owner,
              dmg: Math.max(1, (def.atk + G.players[b.owner].bonus.rangedAtk) - armorOf(t, true)),
              splash: 0, speed: 10, t: -i * 0.08,
              srcDef: { ranged: true }, srcOwner: b.owner,
              total: U.dist(b.cx, b.cy, c.x, c.y) / 10,
            });
          }
        } else b.cooldown = 0.2;
      }
    }
  }
}

function findEnemyForBuilding(b, range) {
  let best = null, bd = range;
  nearbyUnits(b.cx, b.cy, range + 2, _scratch);
  for (const o of _scratch) {
    if (o.dead || o.owner === b.owner || o.owner === G.GAIA) continue;
    const d = edgeDistance(o, b);
    if (d < bd) { bd = d; best = o; }
  }
  return best;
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

// ---------------------------------------------------------------------------
// Queue / research API
// ---------------------------------------------------------------------------
function queueUnit(b, type) {
  const p = G.players[b.owner];
  const def = UNITS[type];
  if (!def) return 'unknown';
  if (def.age > p.age) return 'age';
  if (p.pop + (def.pop || 1) > p.popCap) return 'pop';
  if (!canAfford(p, def.cost)) return 'res';
  if (b.queue.length >= 12) return 'full';
  pay(p, def.cost);
  b.queue.push({ kind: 'unit', type, t: 0, total: def.buildTime / (1 + p.bonus.trainSpeed) });
  recomputePop(p);
  return null;
}

function queueTech(b, id) {
  const p = G.players[b.owner];
  const t = TECHS[id];
  if (!t || p.techs[id]) return 'done';
  if (t.age > p.age) return 'age';
  if (t.needs) for (const req of t.needs) if (p.techs[req] !== true) return 'needs';
  if (!canAfford(p, t.cost)) return 'res';
  if (b.queue.some((q) => q.kind === 'tech')) return 'full';
  pay(p, t.cost);
  p.techs[id] = 'researching';
  b.queue.push({ kind: 'tech', type: id, t: 0, total: t.time / (1 + p.bonus.researchSpeed) });
  return null;
}

function applyTech(p, id) {
  const t = TECHS[id];
  p.techs[id] = true;
  for (const k in t.effect) p.bonus[k] = (p.bonus[k] || 0) + t.effect[k];
  if (t.effect.villagerHp) {
    for (const u of G.units) {
      if (!u.dead && u.owner === p.id && u.type === 'villager') {
        u.maxHp += t.effect.villagerHp; u.hp += t.effect.villagerHp;
      }
    }
  }
  if (p.id === G.humanId) G.toast(`${t.name} erforscht`);
}

// Advancing is an economic problem, not just a savings problem: the next age
// wants goods, a population of a given class, and specific buildings standing.
function ageBlockers(p) {
  const next = p.age + 1;
  if (next >= AGES.length) return ['max'];
  const a = AGES[next];
  const out = [];
  if (a.needClass) {
    const have = Math.floor(p.popByClass[a.needClass] || 0);
    if (have < a.needPop) {
      out.push(`${have}/${a.needPop} ${POP_CLASS_BY_KEY[a.needClass].name}`);
    }
  }
  for (const req of a.needBuildings || []) {
    if (!hasBuilding(p.id, req)) out.push(BUILDINGS[req].name);
  }
  for (const m of missingFor(p, a.cost)) out.push(m);
  return out;
}

function advanceAge(b) {
  const p = G.players[b.owner];
  if (p.advancing) return 'busy';
  const next = p.age + 1;
  if (next >= AGES.length) return 'max';
  if (ageBlockers(p).length) return 'req';
  const a = AGES[next];
  pay(p, a.cost);
  p.advancing = true;
  b.queue.push({ kind: 'age', age: next, t: 0, total: a.time });
  return null;
}

function cancelQueueItem(b, idx) {
  const job = b.queue[idx];
  if (!job) return;
  const p = G.players[b.owner];
  if (job.kind === 'unit') refund(p, UNITS[job.type].cost);
  else if (job.kind === 'tech') { refund(p, TECHS[job.type].cost); delete p.techs[job.type]; }
  else if (job.kind === 'age') { refund(p, AGES[job.age].cost); p.advancing = false; }
  b.queue.splice(idx, 1);
  recomputePop(p);
}

function ungarrison(b) {
  while (b.garrison.length) {
    const u = b.garrison.pop();
    const t = G.world.findFreeTile(b.cx, b.cy + b.h / 2, 10);
    u.dead = false;
    u.garrisoned = null;
    u.order = { type: 'idle' };
    u.path = null;
    if (t) { u.x = t.x + 0.5; u.y = t.y + 0.5; } else { u.x = b.cx; u.y = b.cy; }
    if (!G.units.includes(u)) G.units.push(u);
  }
  recomputePop(G.players[b.owner]);
}

if (typeof module !== 'undefined') {
  module.exports = { makePlayer, spawnUnit, spawnBuilding, updateUnit, updateBuilding };
}
