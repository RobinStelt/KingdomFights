// ---------------------------------------------------------------------------
// _simharness.js - the client simulation without renderer or transport.
//
// Loaded into a VM context by the determinism and network tests so both drive
// exactly the same simulation code the browser runs. Anything that diverges
// from src/game.js's simTick would make these tests worthless, so keep the two
// in step.
// ---------------------------------------------------------------------------
'use strict';

var TICK_DT = 0.05;
var TICKS_PER_TURN = 3;

var G = {
  world: null, nodes: [], units: [], buildings: [], players: [], ais: [],
  projectiles: [], effects: [], hash: new Map(),
  unitById: new Map(), buildingById: new Map(), selection: new Set(),
  nextId: 1, tick: 0, time: 0, rng: null, seed: 0, prodTimer: 0, netTimer: 0,
  humanId: 0, GAIA: -99, revealAll: true, dirtySelection: false,
  animalTimer: 0, fogTimer: 0,
  toast: function () {},
};

var TURN_INPUT = {};
var Net = { mode: 'local', slot: 0, players: [], localQueue: [], turnCmds: new Map(), waiting: false };

function submitCommand(cmd) { /* tests inject commands through TURN_INPUT */ }

function beginTick(tick) {
  if (tick % TICKS_PER_TURN !== 0) return;
  var turn = tick / TICKS_PER_TURN;
  var cmds = TURN_INPUT[turn] || [];
  for (var i = 0; i < cmds.length; i++) {
    executeCommand(JSON.parse(JSON.stringify(cmds[i])));
  }
}

// Mirrors net.js stateHash exactly.
function stateHash() {
  var h = 2166136261;
  function mix(v) { h ^= (v | 0); h = Math.imul(h, 16777619); }
  mix(G.tick); mix(G.units.length); mix(G.buildings.length); mix(G.nextId);
  for (var i = 0; i < G.units.length; i++) {
    var u = G.units[i];
    mix(u.id); mix(u.x * 512); mix(u.y * 512); mix(u.hp * 16);
    mix(u.order.type.charCodeAt(0) + (u.order.type.length << 8));
  }
  for (var j = 0; j < G.buildings.length; j++) {
    var b = G.buildings[j];
    mix(b.id); mix(b.hp * 16); mix(b.queue.length); mix(b.complete ? 1 : 0);
    mix(b.buildProgress * 4096);
    mix((b.prog || 0) * 4096); mix((b.residents || 0) * 64); mix(b.status ? b.status.length : 0);
  }
  for (var k = 0; k < G.players.length; k++) {
    var p = G.players[k];
    mix(p.age);
    for (var r = 0; r < RES.length; r++) mix(p.res[RES[r]] * 16);
    mix(p.residents * 64); mix(p.satisfaction * 1024);
  }
  for (var n = 0; n < G.nodes.length; n++) {
    if (!G.nodes[n].dead) { mix(G.nodes[n].id); mix(G.nodes[n].amount * 16); }
  }
  return h >>> 0;
}

// A few stand-ins for the browser-only globals the savegame code touches, so
// src/save.js can be loaded into this harness unchanged.
var Cam = { wx: 0, wy: 0, zoom: 1 };
var Input = { groups: {} };
function clampCam() {}
function updateFog() {}
function fromSelKey() { return null; }

// Mirrors setupMatch() in src/game.js, minus camera/fog/UI: a cleared state and
// a generated map, but not a single unit yet. Same options object as the real
// one, so a savegame restored in here takes the same path.
function setupMatch(opts) {
  var size = opts.size, seed = opts.seed, slots = opts.players;
  G.seed = seed >>> 0;
  G.rng = U.makeRng(G.seed ^ 0x9e3779b9);
  var gen = generateMap(size, G.seed, slots.length);
  G.world = gen.world; G.nodes = gen.nodes;
  G.units = []; G.buildings = []; G.players = []; G.ais = [];
  G.projectiles = []; G.effects = [];
  G.unitById = new Map(); G.buildingById = new Map();
  G.nextId = 1; G.tick = 0; G.time = 0; G.animalTimer = 0; G.prodTimer = 0; G.netTimer = 0;

  for (var i = 0; i < slots.length; i++) {
    G.players.push(makePlayer(i, slots[i].name, PLAYER_COLORS[i % PLAYER_COLORS.length], !slots[i].ai));
    G.players[i].fog = new Fog(size, size);
  }
  for (var a = 0; a < slots.length; a++) if (slots[a].ai) G.ais.push(makeAI(a, slots[a].ai));

  G.nodeHome = G.nodes.map(function (n) { return n.y * size + n.x; });
  historyInit(G.players.length);
  G.setup = { size: size, seed: G.seed, players: slots, mySlot: 0 };
}

// Mirrors startGame(): the opening settlement on top of the generated map.
function startGame(opts) {
  setupMatch(opts);
  var size = G.setup.size;

  var START_RING = [[3, 0], [0, 3], [-3, 0], [0, -3], [2, 2], [-2, -2]];
  for (var s = 0; s < G.players.length; s++) {
    var sp = G.world.startPositions[s];
    var tx = U.clamp(sp.x - 2, 2, size - 6), ty = U.clamp(sp.y - 2, 2, size - 6);
    for (var y = ty - 1; y <= ty + 4; y++) {
      for (var x = tx - 1; x <= tx + 4; x++) {
        if (!G.world.inBounds(x, y)) continue;
        var nid = G.world.nodeAt[G.world.i(x, y)];
        if (nid >= 0 && !G.nodes[nid].dead) killNode(G.nodes[nid]);
      }
    }
    var tc = spawnBuilding('towncenter', s, tx, ty, true);
    var freeNear = (function (center) {
      return function (dx, dy) {
        var t = G.world.findFreeTile(center.cx + dx, center.cy + dy, 14);
        return t ? { x: t.x + 0.5, y: t.y + 0.5 } : { x: center.cx, y: center.cy + center.h / 2 + 1 };
      };
    })(tc);
    for (var v = 0; v < 4; v++) {
      var o = START_RING[v];
      var t2 = freeNear(o[0], o[1]);
      var u = spawnUnit('villager', s, t2.x, t2.y);
      var n = findNearestNode(u.x, u.y, v < 2 ? 'meat' : 'wood', 25);
      if (n) orderGather(u, n);
    }
    var st = freeNear(2, 2);
    spawnUnit('scout', s, st.x, st.y);
    var sp2 = findBuildSpot(s, tc.cx + 5, tc.cy + 5, 'storehouse', 10);
    if (sp2) spawnBuilding('storehouse', s, sp2.x, sp2.y, true);
    for (var hh = 0; hh < 2; hh++) {
      var hs = findBuildSpot(s, tc.cx - 4, tc.cy + 4 + hh * 3, 'hut', 10);
      if (hs) spawnBuilding('hut', s, hs.x, hs.y, true);
    }
    recomputePop(G.players[s]);
  }
}

function updateAnimals() {
  for (var i = 0; i < G.nodes.length; i++) {
    var n = G.nodes[i];
    if (n.dead) continue;
    if (n.type !== 'sheep' && n.type !== 'deer') continue;
    if (n.amount < n.maxAmount) continue;
    if (G.rng() < 0.004) {
      var nx = U.clamp(n.x + U.randInt(G.rng, -1, 1), 1, G.world.w - 2);
      var ny = U.clamp(n.y + U.randInt(G.rng, -1, 1), 1, G.world.h - 2);
      if (G.world.passable(nx, ny) && G.world.nodeAt[G.world.i(nx, ny)] < 0) {
        G.world.nodeAt[G.world.i(n.x, n.y)] = -1;
        n.x = nx; n.y = ny;
        G.world.nodeAt[G.world.i(nx, ny)] = n.id;
      }
    }
  }
}

function cleanupDead() {
  var k = 0, i;
  for (i = 0; i < G.units.length; i++) {
    var u = G.units[i];
    if (u.dead) { if (!u.garrisoned) G.unitById.delete(u.id); continue; }
    G.units[k++] = u;
  }
  G.units.length = k;
  k = 0;
  for (i = 0; i < G.buildings.length; i++) {
    var b = G.buildings[i];
    if (b.dead) { G.buildingById.delete(b.id); continue; }
    G.buildings[k++] = b;
  }
  G.buildings.length = k;
}

// Mirrors simTick() in src/game.js.
function simTick(dt) {
  beginTick(G.tick);
  G.time += dt;
  U.resetPathBudget(2500);
  rebuildHash();
  for (var i = 0; i < G.units.length; i++) updateUnit(G.units[i], dt);
  for (var j = 0; j < G.buildings.length; j++) updateBuilding(G.buildings[j], dt);
  updateProjectiles(dt);
  updateEconomy(dt);
  for (var a = 0; a < G.ais.length; a++) aiUpdate(G.ais[a], dt);
  G.animalTimer -= dt;
  if (G.animalTimer <= 0) { G.animalTimer = 0.5; updateAnimals(); }
  cleanupDead();
  historyTick();
  G.tick++;
}

// Run N ticks, returning the state hash at the end of every turn.
function runTicks(ticks) {
  var out = [];
  for (var i = 0; i < ticks; i++) {
    simTick(TICK_DT);
    if (G.tick % TICKS_PER_TURN === 0) out.push(stateHash());
  }
  return out;
}
