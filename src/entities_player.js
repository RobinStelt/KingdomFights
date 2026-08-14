// ---------------------------------------------------------------------------
// entities_player.js - player state: starting resources, the cost/afford
// helpers, and population bookkeeping (there is exactly one population pool,
// shared between housing, workshops and the army).
// ---------------------------------------------------------------------------
'use strict';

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
