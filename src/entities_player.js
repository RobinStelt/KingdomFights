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
    residents: 0, workersFree: 0, workersUsed: 0, storeCount: 0,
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
  for (const u of G.units) if (!u.dead && u.owner === p.id) unitPop += u.def.pop || 1;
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

function setWorkers(b, n) {
  const def = b.def;
  if (!def.workers) return 0;
  const p = G.players[b.owner];
  const cur = b.workers || 0;
  let want = U.clamp(Math.round(n), 0, def.workers);
  if (want > cur) want = cur + Math.min(want - cur, freePopulation(p));
  if (want === cur) return cur;
  b.workers = want;
  recomputePop(p);
  G.dirtySelection = true;
  return want;
}

// Newly finished workshops hire whoever is spare, so the common case needs no
// clicking; the player only intervenes when people get scarce.
function autoStaff(b) {
  if (!b.def.workers) return;
  setWorkers(b, b.def.workers);
}
