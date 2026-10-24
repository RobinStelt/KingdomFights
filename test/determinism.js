// ---------------------------------------------------------------------------
// determinism.js - the test lockstep lives or dies by.
//
// Runs two completely independent simulations of the same match in two separate
// VM contexts, feeds them the identical command stream, and compares the state
// fingerprint every turn. The first turn where they disagree is reported, since
// that is where the real bug is -- a desync noticed later is already useless.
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
  'content_unit.js', 'world.js',
  'entities_core.js', 'entities_player.js', 'entities_stats.js', 'entities_spawn.js',
  'entities_movement.js', 'entities_gather.js', 'entities_build.js', 'entities_combat.js',
  'entities_unit.js', 'entities_building.js', 'entities_research.js', 'stats_history.js',
  'production.js', 'commands.js', 'ai.js'];

// The client simulation, shared with the network test so both drive identical code.
const HARNESS = fs.readFileSync(path.join(__dirname, '_simharness.js'), 'utf8');

function makeInstance(label) {
  const ctx = vm.createContext({
    console: { log: () => {} },
    Math, Date, JSON,
    performance: { now: () => 0 },
  });
  for (const f of SRC) {
    vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: `${label}:${f}` });
  }
  vm.runInContext(HARNESS, ctx, { filename: `${label}:harness` });
  return ctx;
}

// ---------------------------------------------------------------------------
// A scripted command stream, so the test covers the paths a real player uses
// (movement, gathering, construction, training, research) and not just the AI.
// ---------------------------------------------------------------------------
function buildCommandScript(turns) {
  const rng = (() => { let a = 0xC0FFEE; return () => { a = (a * 1664525 + 1013904223) >>> 0; return a / 4294967296; }; })();
  const script = {};
  const push = (turn, cmd) => { (script[turn] = script[turn] || []).push(cmd); };

  for (let turn = 4; turn < turns; turn += 7) {
    const p = 0;
    const r = rng();
    if (r < 0.30) {
      push(turn, { c: 'mv', p, u: [2, 3, 4, 5], x: 20 + rng() * 70, y: 20 + rng() * 70 });
    } else if (r < 0.50) {
      push(turn, { c: 'tr', p, b: 1, t: 'villager' });
    } else if (r < 0.62) {
      push(turn, { c: 'bd', p, u: [2, 3], t: 'house', x: 30 + ((rng() * 50) | 0), y: 30 + ((rng() * 50) | 0) });
    } else if (r < 0.72) {
      push(turn, { c: 'st', p, u: [4, 5] });
    } else if (r < 0.82) {
      push(turn, { c: 'am', p, u: [6], x: 20 + rng() * 70, y: 20 + rng() * 70 });
    } else if (r < 0.90) {
      push(turn, { c: 'rs', p, b: 1, t: 'loom' });
    } else {
      push(turn, { c: 'ga', p, u: [2, 3, 4], n: (rng() * 400) | 0 });
    }
  }
  return script;
}

// ---------------------------------------------------------------------------
function run() {
  const MINUTES = parseFloat(process.argv[2] || '12');
  const SEED = parseInt(process.argv[3] || '20260807', 10);
  const SIZE = 112;
  const ticks = Math.floor((MINUTES * 60) / 0.05);
  const turns = Math.floor(ticks / 3);

  const slots = [
    { name: 'A', ai: null },
    { name: 'B', ai: 'standard' },
  ];

  console.log(`Determinismus-Test: 2 unabhängige Simulationen, Seed ${SEED}, ${MINUTES} Minuten (${ticks} Ticks / ${turns} Turns)`);

  const script = buildCommandScript(turns);
  const scriptJson = JSON.stringify(script);
  const slotsJson = JSON.stringify(slots);

  const results = [];
  for (const label of ['A', 'B']) {
    const t0 = Date.now();
    const ctx = makeInstance(label);
    vm.runInContext(`TURN_INPUT = ${scriptJson};`, ctx);
    vm.runInContext(`startGame({ size: ${SIZE}, seed: ${SEED}, players: ${slotsJson} });`, ctx);
    const hashes = vm.runInContext(`runTicks(${ticks})`, ctx);
    const state = vm.runInContext(
      'JSON.stringify({units:G.units.length,buildings:G.buildings.length,tick:G.tick,' +
      'res:G.players.map(function(p){return [p.res.food|0,p.res.wood|0,p.res.gold|0,p.res.stone|0];}),' +
      'age:G.players.map(function(p){return p.age;})})', ctx);
    results.push({ label, hashes, state: JSON.parse(state), ms: Date.now() - t0 });
    console.log(`  Instanz ${label}: ${hashes.length} Turns simuliert in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
  }

  const [a, b] = results;
  let firstDiff = -1;
  const n = Math.min(a.hashes.length, b.hashes.length);
  for (let i = 0; i < n; i++) {
    if (a.hashes[i] !== b.hashes[i]) { firstDiff = i; break; }
  }

  console.log('');
  if (a.hashes.length !== b.hashes.length) {
    console.log(`FEHLGESCHLAGEN: unterschiedliche Turn-Anzahl (${a.hashes.length} vs ${b.hashes.length})`);
    process.exit(1);
  }
  if (firstDiff >= 0) {
    console.log(`FEHLGESCHLAGEN: Divergenz ab Turn ${firstDiff} (Tick ${firstDiff * 3}, t=${(firstDiff * 0.15).toFixed(1)}s)`);
    console.log(`  A: ${a.hashes[firstDiff]}   B: ${b.hashes[firstDiff]}`);
    console.log(`  letzter übereinstimmender Turn: ${firstDiff - 1}`);
    console.log('  Endzustand A:', JSON.stringify(a.state));
    console.log('  Endzustand B:', JSON.stringify(b.state));
    process.exit(1);
  }

  console.log(`BESTANDEN: ${n} Turns (${ticks} Ticks, ${MINUTES} Spielminuten) bitgenau identisch.`);
  console.log(`  finaler Hash: ${a.hashes[n - 1]}`);
  console.log(`  Endzustand:   ${JSON.stringify(a.state)}`);
  console.log(`  Befehle im Skript: ${Object.values(script).reduce((s, c) => s + c.length, 0)}`);
}

run();
