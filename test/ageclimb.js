// ---------------------------------------------------------------------------
// ageclimb.js - can a player actually reach the Imperial Age?
//
//   node test/ageclimb.js [minutes] [seed]
//
// Plays an AI match and, every simulated minute, records for each player which
// age they are in and exactly what `ageBlockers` says is missing. A tree that
// is consistent on paper (test/content.js) can still be unclimbable in play --
// the resource that gates the next age may be one nobody ever produces, or the
// population class it needs may be one the economy never grows.
// ---------------------------------------------------------------------------
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.join(__dirname, '..');
const SRC = ['utils.js', 'content_res.js',
  'content_build_core.js', 'content_build_infra.js', 'content_build_housing.js',
  'content_build_food.js', 'content_build_raw.js', 'content_build_craft.js',
  'content_build_water.js', 'content_build_culture.js', 'content_build_military.js',
  'content_unit.js',
  'world.js', 'entities_core.js', 'entities_player.js', 'entities_stats.js',
  'entities_spawn.js', 'entities_movement.js', 'entities_gather.js', 'entities_build.js',
  'entities_combat.js', 'entities_unit.js', 'entities_building.js', 'entities_research.js', 'stats_history.js',
  'production.js', 'commands.js', 'ai.js'];

const minutes = parseFloat(process.argv[2] || '40');
const seed = parseInt(process.argv[3] || '7', 10);

const ctx = vm.createContext({
  console: { log: () => {} }, Math, Date, JSON,
  performance: { now: () => Number(process.hrtime.bigint()) / 1e6 },
});
for (const f of SRC) {
  vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: f });
}
vm.runInContext(fs.readFileSync(path.join(__dirname, '_simharness.js'), 'utf8'),
  ctx, { filename: 'harness' });

vm.runInContext(`
  startGame({ size: 120, seed: ${seed}, players: [
    { name: 'A', ai: 'standard' },
    { name: 'B', ai: 'standard' },
  ] });
`, ctx);

const TICK = 0.05;
const perMin = Math.round(60 / TICK);
const total = Math.round(minutes * 60 / TICK);
const log = [];
for (let t = 0; t < total; t += perMin) {
  vm.runInContext(`runTicks(${perMin})`, ctx);
  const row = vm.runInContext(`JSON.stringify(G.players.map(p => ({
    age: p.age, pop: Math.floor(p.pop), max: p.popMax,
    cls: Object.fromEntries(Object.entries(p.popByClass || {})
      .map(([k, v]) => [k, Math.floor(v)])),
    need: ageBlockers(p),
    res: Object.fromEntries(['wood','stone','meat','bread','planks','bricks','copper',
      'iron','coins','tools','ironore','coal','clay'].map(k => [k, Math.floor(p.res[k] || 0)])),
    prod: G.buildings.filter(b => !b.dead && b.owner === p.id && b.complete
        && b.def.workers).map(b => b.type + ':' + (b.workers || 0) + '/' + b.def.workers
        + (b.status && b.status !== 'ok' ? '(' + b.status + ')' : '')),
    free: Math.floor(p.workersFree || 0),
  })))`, ctx);
  log.push({ min: Math.round((t + perMin) / perMin), p: JSON.parse(row) });
}

let last = null;
for (const e of log) {
  const sig = e.p.map((q) => q.age + '|' + q.need.join(',')).join(' // ');
  if (sig !== last) {
    console.log(`min ${String(e.min).padStart(3)}  ` + e.p.map((q, i) =>
      `P${i} Zeitalter ${q.age} Pop ${q.pop}/${q.max} fehlt: ${q.need.join(', ') || '-'}`).join('   |   '));
    last = sig;
  }
}
const end = log[log.length - 1].p;
console.log('\nEnde nach %d min: %s', minutes,
  end.map((q, i) => `P${i} Zeitalter ${q.age}`).join(', '));
console.log('Klassen P0:', JSON.stringify(end[0].cls));
console.log('Rohstoffe P0:', JSON.stringify(end[0].res));
console.log('Freie Arbeiter P0:', end[0].free);
console.log('Betriebe P0:', end[0].prod.join('  '));
const best = Math.max(...end.map((q) => q.age));
if (best < 7) {
  console.log(`\nSTECKENGEBLIEBEN in Zeitalter ${best}: ${end[0].need.join(', ')}`);
  process.exitCode = 1;
} else {
  console.log('\nBESTANDEN: die Imperialzeit ist erreichbar.');
}
