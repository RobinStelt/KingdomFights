// ---------------------------------------------------------------------------
// headless.js - balance and performance probe.
//
// Plays a full AI-vs-AI match with no browser and reports economy, ages, army
// sizes, losses and pathfinding cost. Use it to check that a balance or
// performance change did what you expected before opening a browser.
//
//   node test/headless.js [minutes] [seed] [difficulty]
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
const hrnow = () => Number(process.hrtime.bigint()) / 1e6;

const ctx = vm.createContext({
  console: { log: () => {} }, Math, Date, JSON, performance: { now: hrnow },
});
for (const f of SRC) {
  vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: f });
}
vm.runInContext(fs.readFileSync(path.join(__dirname, '_simharness.js'), 'utf8'), ctx, { filename: 'harness' });

// Timing + reporting on top of the shared harness.
vm.runInContext(`
function runMatch(ticks) {
  var tickMs = [];
  var peak = 0;
  for (var i = 0; i < ticks; i++) {
    var t = performance.now();
    simTick(TICK_DT);
    tickMs.push(performance.now() - t);
    if (G.units.length > peak) peak = G.units.length;
  }
  tickMs.sort(function (a, b) { return a - b; });
  var players = [];
  for (var p = 0; p < G.players.length; p++) {
    var pl = G.players[p];
    var vills = 0, army = 0, idle = 0;
    for (var u = 0; u < G.units.length; u++) {
      var un = G.units[u];
      if (un.owner !== p) continue;
      if (un.type === 'villager') vills++; else army++;
      if (un.order.type === 'idle') idle++;
    }
    var bl = {};
    for (var b = 0; b < G.buildings.length; b++) {
      if (G.buildings[b].owner === p) bl[G.buildings[b].type] = (bl[G.buildings[b].type] || 0) + 1;
    }
    players.push({
      player: p, age: AGES[pl.age].name, pop: pl.pop + '/' + pl.popCap,
      vills: vills, army: army, idle: idle,
      res: { f: pl.res.food | 0, w: pl.res.wood | 0, g: pl.res.gold | 0, s: pl.res.stone | 0 },
      gathered: {
        f: pl.stats.gathered.food | 0, w: pl.stats.gathered.wood | 0,
        g: pl.stats.gathered.gold | 0, s: pl.stats.gathered.stone | 0,
      },
      killed: pl.stats.killed, lost: pl.stats.lost, buildings: bl,
    });
  }
  return {
    players: players,
    timing: {
      ticks: ticks, units_peak: peak, units_end: G.units.length,
      ms_mean: +(tickMs.reduce(function (a, b) { return a + b; }, 0) / tickMs.length).toFixed(3),
      ms_median: +tickMs[(tickMs.length / 2) | 0].toFixed(3),
      ms_p99: +tickMs[(tickMs.length * 0.99) | 0].toFixed(3),
      ms_max: +tickMs[tickMs.length - 1].toFixed(3),
    },
    path: U.stats,
    nodesLeft: G.nodes.filter(function (n) { return !n.dead; }).length,
  };
}
`, ctx);

const minutes = parseFloat(process.argv[2] || '15');
const seed = parseInt(process.argv[3] || '777', 10);
const difficulty = process.argv[4] || 'standard';
const ticks = Math.floor((minutes * 60) / 0.05);

const slots = [
  { name: 'P0', ai: difficulty },
  { name: 'P1', ai: difficulty },
];

vm.runInContext(`startGame({ size: 112, seed: ${seed}, players: ${JSON.stringify(slots)} });`, ctx);
const t0 = Date.now();
const result = vm.runInContext(`runMatch(${ticks})`, ctx);
const wall = (Date.now() - t0) / 1000;

console.log(`--- ${minutes} Spielminuten, Seed ${seed}, Schwierigkeit ${difficulty}, Laufzeit ${wall.toFixed(1)}s ---`);
console.log(JSON.stringify(result, null, 1));
