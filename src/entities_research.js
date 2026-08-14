// ---------------------------------------------------------------------------
// entities_research.js - the queue/research API: queuing a unit or tech,
// applying a finished tech's effects, age-up requirements, cancelling a
// queued job, and ungarrisoning a building.
// ---------------------------------------------------------------------------
'use strict';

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
