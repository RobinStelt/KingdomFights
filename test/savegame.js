// ---------------------------------------------------------------------------
// savegame.js - does a loaded match continue into the same future?
//
// Comparing the state right after loading is the weak test: it only proves the
// hash inputs survived. The real question is whether *everything the simulation
// reads* survived, and the only honest way to ask it is to let both timelines
// run on. So the test forks the match at a chosen tick:
//
//   original:  ... tick T ──────────────► hashes for the next N turns
//   restored:  save at T → load → ──────► hashes for the same N turns
//
// A field the savegame forgot -- a cooldown, an AI timer, the RNG word, the
// gatherer count on a berry bush -- shows up as the first differing turn.
// Because the whole simulation is deterministic (lockstep demands it), a single
// differing bit anywhere is guaranteed to surface.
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
  'production.js', 'commands.js', 'ai.js', 'save.js'];
const HARNESS = fs.readFileSync(path.join(__dirname, '_simharness.js'), 'utf8');

function makeInstance(label) {
  const ctx = vm.createContext({
    console: { log: () => {} },
    Math, Date, JSON, Map, Set,
    performance: { now: () => 0 },
    // save.js reaches for localStorage only through saveStore(); this test
    // exercises the serialisation, not the browser store.
    localStorage: undefined,
  });
  for (const f of SRC) {
    vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: `${label}:${f}` });
  }
  vm.runInContext(HARNESS, ctx, { filename: `${label}:harness` });
  return ctx;
}

// ---------------------------------------------------------------------------
function run() {
  const MINUTES = parseFloat(process.argv[2] || '8');
  const SEED = parseInt(process.argv[3] || '20260810', 10);
  const SIZE = 112;
  const ticks = Math.floor((MINUTES * 60) / 0.05);
  const forkTick = Math.floor(ticks * 0.6);      // save well into the match
  const restTicks = ticks - forkTick;

  // Two AIs, so the fork happens in a match with armies, queues, garrisons and
  // arrows in the air -- the state a quiet opening never produces.
  const slots = [{ name: 'A', ai: 'standard' }, { name: 'B', ai: 'hard' }];
  const slotsJson = JSON.stringify(slots);

  console.log(`Speicherstand-Test: Seed ${SEED}, ${MINUTES} Minuten, Fork bei Tick ${forkTick}`
    + ` (${restTicks} Ticks / ${Math.floor(restTicks / 3)} Turns Vergleich)`);

  const ctx = makeInstance('sim');
  vm.runInContext(`startGame({ size: ${SIZE}, seed: ${SEED}, players: ${slotsJson} });`, ctx);
  vm.runInContext(`runTicks(${forkTick});`, ctx);

  const summary = vm.runInContext(`(function () {
    return { units: G.units.length, buildings: G.buildings.length,
             projectiles: G.projectiles.length, age: G.players[0].age,
             garrison: G.buildings.reduce((s, b) => s + b.garrison.length, 0) };
  })()`, ctx);
  console.log(`  bei Tick ${forkTick}: ${summary.units} Einheiten, ${summary.buildings} Gebäude,`
    + ` ${summary.garrison} einquartiert, ${summary.projectiles} Geschosse, Zeitalter ${summary.age}`);

  // --- the save itself ----------------------------------------------------
  const blob = vm.runInContext('JSON.stringify(serializeGame("test"))', ctx);
  console.log(`  Spielstand: ${(blob.length / 1024).toFixed(0)} KB JSON`);

  // --- timeline A: keep playing ------------------------------------------
  const original = vm.runInContext(`runTicks(${restTicks})`, ctx);

  // --- timeline B: load into a fresh context and play the same span -------
  const ctx2 = makeInstance('load');
  ctx2.SAVE_BLOB = blob;
  vm.runInContext('applySave(JSON.parse(SAVE_BLOB));', ctx2);

  const loadedTick = vm.runInContext('G.tick', ctx2);
  const restored = vm.runInContext(`runTicks(${restTicks})`, ctx2);

  // --- compare ------------------------------------------------------------
  const problems = [];
  if (loadedTick !== forkTick) problems.push(`geladener Tick ${loadedTick} statt ${forkTick}`);

  let firstDiff = -1;
  for (let i = 0; i < original.length; i++) {
    if (original[i] !== restored[i]) { firstDiff = i; break; }
  }
  if (firstDiff >= 0) {
    const turn = Math.floor(forkTick / 3) + firstDiff + 1;
    problems.push(`Abweichung ab Turn ${turn} (Tick ~${(turn * 3)}):`
      + ` ${original[firstDiff]} statt ${restored[firstDiff]}`);
  }

  const after = vm.runInContext(`(function () {
    return { units: G.units.length, buildings: G.buildings.length, tick: G.tick };
  })()`, ctx2);
  const afterA = vm.runInContext(`(function () {
    return { units: G.units.length, buildings: G.buildings.length, tick: G.tick };
  })()`, ctx);
  console.log(`  nach ${restTicks} weiteren Ticks: ${afterA.units}/${afterA.buildings} original,`
    + ` ${after.units}/${after.buildings} geladen`);
  console.log(`  ${original.length} Turn-Hashes verglichen`);

  console.log('');
  if (problems.length) {
    console.log('FEHLGESCHLAGEN: ' + problems.join(' · '));
    process.exit(1);
  }
  console.log('BESTANDEN: Der geladene Spielstand läuft Tick für Tick identisch weiter.');
}

run();
