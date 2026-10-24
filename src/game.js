// ---------------------------------------------------------------------------
// game.js - global state, match setup, fixed-timestep loop, victory conditions
// ---------------------------------------------------------------------------
'use strict';

const G = {
  canvas: null, ctx: null, minimap: null, mmCtx: null,
  world: null, nodes: [], units: [], buildings: [], players: [], ais: [],
  projectiles: [], effects: [], drawList: [],
  unitById: new Map(), buildingById: new Map(), hash: new Map(),
  selection: new Set(),
  nextId: 1, tick: 0, time: 0, paused: false, speed: 1, running: false,
  rng: null, seed: 0,
  humanId: 0, GAIA: -1,
  viewFog: null, revealAll: false,
  placing: null, placeValid: false, placeTile: null, hoverTile: null,
  dragSelect: null, dirtySelection: true, attackMoveArmed: false,
  toast: null, gameOver: false,
  fogTimer: 0, animalTimer: 0, uiTimer: 0,
  accumulator: 0, simMsAvg: 0, prodTimer: 0, netTimer: 0,
};
G.toast = (m, w) => toast(m, w);

// ---------------------------------------------------------------------------
// Keep the drawing buffers the same size as their CSS boxes. Relying on the
// window `resize` event alone is not enough: the layout can change without one
// (panels reflowing, the window being restored), and a canvas whose pixel size
// disagrees with its CSS size silently offsets every mouse click.
function resizeCanvas() {
  const vp = document.getElementById('viewport');
  const w = Math.max(1, vp.clientWidth), h = Math.max(1, vp.clientHeight);
  if (G.canvas.width !== w || G.canvas.height !== h) {
    G.canvas.width = w;
    G.canvas.height = h;
  }
  const mmw = G.minimap.parentElement;
  const mw = Math.max(1, mmw.clientWidth - 4), mh = Math.max(1, mmw.clientHeight - 4);
  if (G.minimap.width !== mw || G.minimap.height !== mh) {
    G.minimap.width = mw;
    G.minimap.height = mh;
  }
}

// ---------------------------------------------------------------------------
// Match setup. `opts.players` describes every slot in play order; the identical
// array must exist on every client, which is why the server hands it out.
// ---------------------------------------------------------------------------
// Everything a match needs before the first unit exists: a cleared state, the
// generated map and the player list. A new game and a loaded one share it --
// the map comes out of the seed either way, so a savegame never has to carry
// the terrain, only what happened on top of it.
function setupMatch(opts) {
  const size = opts.size || 112;
  const seed = (opts.seed === undefined ? (Math.random() * 1e9) | 0 : opts.seed) >>> 0;
  const slots = opts.players && opts.players.length
    ? opts.players
    : [{ name: 'Du', ai: null }, { name: 'Gegner', ai: opts.difficulty || 'standard' }];

  G.nodes = []; G.units = []; G.buildings = []; G.players = []; G.ais = [];
  G.projectiles = []; G.effects = [];
  G.unitById.clear(); G.buildingById.clear(); G.selection.clear();
  G.nextId = 1; G.tick = 0; G.time = 0; G.gameOver = false; G.paused = false;
  G.revealAll = false; G.placing = null; G.accumulator = 0;
  G.prodTimer = 0; G.netTimer = 0; G.roadDrag = null;
  UI.cardMode = null; UI.lastSig = '';
  Input.groups = {};

  // Every consumer of randomness inside the simulation draws from this one
  // stream, so the same seed replays the same match on every machine.
  G.seed = seed;
  G.rng = U.makeRng(seed ^ 0x9e3779b9);

  prepareMinimap(size);

  const gen = generateMap(size, seed, slots.length);
  G.world = gen.world;
  G.nodes = gen.nodes;

  for (let i = 0; i < slots.length; i++) {
    G.players.push(makePlayer(i, slots[i].name, PLAYER_COLORS[i % PLAYER_COLORS.length], !slots[i].ai));
  }
  for (const p of G.players) p.fog = new Fog(size, size);

  G.humanId = opts.mySlot || 0;
  G.viewFog = G.players[G.humanId].fog;

  for (let i = 0; i < slots.length; i++) {
    if (slots[i].ai) G.ais.push(makeAI(i, slots[i].ai));
  }

  // The resource nodes as the generator left them. A savegame stores only the
  // nodes that differ from this, which is a few hundred instead of thousands.
  G.nodeHome = G.nodes.map((n) => n.y * size + n.x);
  historyInit(G.players.length);
  G.setup = { size, seed, players: slots.map((s) => ({ name: s.name, ai: s.ai || null })), mySlot: G.humanId };
}

// ---------------------------------------------------------------------------
function startGame(opts) {
  setupMatch(opts);
  const size = G.setup.size;

  // starting town centers + villagers
  const START_RING = [[3, 0], [0, 3], [-3, 0], [0, -3], [2, 2], [-2, -2]];
  for (let i = 0; i < G.players.length; i++) {
    const sp = G.world.startPositions[i];
    const tx = U.clamp(sp.x - 2, 2, size - 6), ty = U.clamp(sp.y - 2, 2, size - 6);
    for (let y = ty - 1; y <= ty + 4; y++) {
      for (let x = tx - 1; x <= tx + 4; x++) {
        if (!G.world.inBounds(x, y)) continue;
        const nid = G.world.nodeAt[G.world.i(x, y)];
        if (nid >= 0 && !G.nodes[nid].dead) killNode(G.nodes[nid]);
      }
    }
    const tc = spawnBuilding('towncenter', i, tx, ty, true);
    const freeNear = (dx, dy) => {
      const t = G.world.findFreeTile(tc.cx + dx, tc.cy + dy, 14);
      return t ? { x: t.x + 0.5, y: t.y + 0.5 } : { x: tc.cx, y: tc.cy + tc.h / 2 + 1 };
    };
    for (let v = 0; v < 4; v++) {
      const o = START_RING[v];
      const t = freeNear(o[0], o[1]);
      const u = spawnUnit('villager', i, t.x, t.y);
      const n = findNearestNode(u.x, u.y, v < 2 ? 'meat' : 'wood', 25);
      if (n) orderGather(u, n);
    }
    const st = freeNear(2, 2);
    spawnUnit('scout', i, st.x, st.y);
    // findBuildSpot below tests the site against the spatial hash, which is
    // only rebuilt inside the tick loop -- without this the starting buildings
    // are planned against an empty map and land on the villagers and scout.
    rebuildHash();

    // A storehouse from the start: without one, nothing a player builds would
    // be connected, and the first ten minutes would be spent confused.
    const spot = findBuildSpot(i, tc.cx + 5, tc.cy + 5, 'storehouse', 10);
    if (spot) spawnBuilding('storehouse', i, spot.x, spot.y, true);
    for (let k = 0; k < 2; k++) {
      const hs = findBuildSpot(i, tc.cx - 4, tc.cy + 4 + k * 3, 'hut', 10);
      if (hs) spawnBuilding('hut', i, hs.x, hs.y, true);
    }
    recomputePop(G.players[i]);
  }

  const home = G.buildings.find((b) => b.owner === G.humanId);
  centerOn(home.cx, home.cy);
  Cam.zoom = 0.9;
  updateFog();

  G.running = true;
  G.dirtySelection = true;
  if (Net.mode === 'net') toast(`Partie gestartet — du spielst ${G.players[G.humanId].name}`);
  else toast('Viel Erfolg! Sammle Nahrung und Holz, baue Häuser und stelle Dorfbewohner her.');
}

// ---------------------------------------------------------------------------
function updateFog() {
  const fog = G.players[G.humanId].fog;
  fog.clearVisible();
  for (const u of G.units) {
    if (u.dead || u.owner !== G.humanId) continue;
    fog.reveal(u.x, u.y, u.def.los);
  }
  for (const b of G.buildings) {
    if (b.dead || b.owner !== G.humanId) continue;
    fog.reveal(b.cx, b.cy, b.def.los);
  }
}

// Merkt sich, wo das Tier stand, und oeffnet das Bewegungsfenster. Rein
// visuell: der Renderer zieht es zwischen `moveStart` und `moveUntil` von
// `fromX/fromY` an den neuen Platz -- der Hase im Bogen, Schaf und Hirsch im
// Schritt. G.time ist Simulationszeit, die Werte gehen nicht in den
// Zustands-Hash ein.
function startHop(n) {
  n.fromX = n.x + 0.5 + (n.ox || 0);
  n.fromY = n.y + 0.5 + (n.oy || 0);
  n.moveStart = G.time;
  n.moveUntil = G.time + animalStride(n.type);
}

// Wohin das Tier schaut, gesetzt nachdem es seinen neuen Platz kennt. Die
// Sprite-Boegen haben acht Reihen, also darf ein Tier nicht quer zu seinem
// eigenen Weg laufen. Zu kurze Wege lassen die Richtung stehen -- sonst
// wuerde ein Hase beim Haken auf der Stelle herumwirbeln.
function faceAlongMove(n) {
  const dx = n.x + 0.5 + (n.ox || 0) - n.fromX;
  const dy = n.y + 0.5 + (n.oy || 0) - n.fromY;
  if (dx * dx + dy * dy > 0.02) n.facing = Math.atan2(dy, dx);
}

// ---------------------------------------------------------------------------
function updateAnimals() {
  for (const n of G.nodes) {
    if (n.dead) continue;
    const roam = RESOURCE_NODES[n.type] && RESOURCE_NODES[n.type].roam;
    if (!roam) continue;
    if (n.amount < n.maxAmount) continue;   // don't wander off while being harvested
    if (G.rng() >= roam) continue;
    // Ein Hase haelt sich nicht an das Feldraster: die meisten Spruenge sind
    // kleine Haken innerhalb seines Feldes, nur der Rest bringt ihn wirklich
    // ein Feld weiter. Der Versatz ist Zierde -- Auswahl, Jagd und Wegfindung
    // rechnen weiter mit n.x/n.y.
    const fidget = RESOURCE_NODES[n.type].fidget || 0;
    if (fidget && G.rng() < fidget) {
      const r = ANIMAL_FIDGET_RANGE;
      startHop(n);
      n.ox = U.clamp((n.ox || 0) + (G.rng() * 2 - 1) * r, -r, r);
      n.oy = U.clamp((n.oy || 0) + (G.rng() * 2 - 1) * r, -r, r);
      faceAlongMove(n);
      continue;
    }
    const nx = U.clamp(n.x + U.randInt(G.rng, -1, 1), 1, G.world.w - 2);
    const ny = U.clamp(n.y + U.randInt(G.rng, -1, 1), 1, G.world.h - 2);
    if (G.world.passable(nx, ny) && G.world.nodeAt[G.world.i(nx, ny)] < 0) {
      startHop(n);
      // Nur raeumen, was einem selbst gehoert -- dieselbe Vorsicht wie in
      // killNode, damit ein Tier nie den Eintrag eines anderen loescht.
      const from = G.world.i(n.x, n.y);
      if (G.world.nodeAt[from] === n.id) G.world.nodeAt[from] = -1;
      n.x = nx; n.y = ny;
      G.world.nodeAt[G.world.i(nx, ny)] = n.id;
      // Auch auf dem neuen Feld landet er irgendwo, nicht in der Mitte. Der
      // Versatz wird dabei neu gewuerfelt statt aufaddiert, sonst schoeben
      // sich die Haken ueber viele Spruenge zu einem Drift auf.
      const r = ANIMAL_FIDGET_RANGE;
      n.ox = (G.rng() * 2 - 1) * r;
      n.oy = (G.rng() * 2 - 1) * r;
      faceAlongMove(n);
    }
  }
}

// ---------------------------------------------------------------------------
// One simulation step. Everything in here must be deterministic: fixed dt,
// seeded rng, no wall-clock reads, no frame-rate-dependent budgets.
// ---------------------------------------------------------------------------
function simTick(dt) {
  beginTick(G.tick);

  G.time += dt;
  U.resetPathBudget(2500);
  rebuildHash();
  for (const u of G.units) updateUnit(u, dt);
  for (const b of G.buildings) updateBuilding(b, dt);
  updateProjectiles(dt);
  updateEconomy(dt);
  for (const ai of G.ais) aiUpdate(ai, dt);

  G.animalTimer -= dt;
  if (G.animalTimer <= 0) { G.animalTimer = 0.5; updateAnimals(); }

  cleanupDead();
  historyTick();
  checkVictory();
  G.tick++;

  // fog is presentation only, so it stays outside the deterministic state
  G.fogTimer -= dt;
  if (G.fogTimer <= 0) { G.fogTimer = 0.2; updateFog(); }
}

// ---------------------------------------------------------------------------
function checkVictory() {
  if (G.gameOver) return;
  for (const p of G.players) {
    if (p.defeated) continue;
    let hasBuildings = false, hasVills = false;
    for (const b of G.buildings) if (!b.dead && b.owner === p.id) { hasBuildings = true; break; }
    if (!hasBuildings) {
      for (const u of G.units) if (!u.dead && u.owner === p.id && u.type === 'villager') { hasVills = true; break; }
    }
    if (!hasBuildings && !hasVills) {
      p.defeated = true;
      toast(`${p.name} wurde besiegt!`, true);
    }
  }
  const alive = G.players.filter((p) => !p.defeated);
  // The match is over for us either when one player is left, or when that
  // player is not us -- resigning with two bots still fighting each other
  // otherwise left the human staring at a map they no longer belonged to.
  const meOut = G.players[G.humanId] && G.players[G.humanId].defeated;
  if (alive.length <= 1 || meOut) {
    G.gameOver = true;
    G.running = false;
    showEndScreen(!meOut && alive.length === 1 && alive[0].id === G.humanId);
  }
}

function showEndScreen(won) {
  historySample();          // one last point, so the curve ends where the match did
  document.getElementById('endTitle').textContent = won ? 'Sieg!' : 'Niederlage';
  document.getElementById('endText').textContent = won
    ? 'Dein Reich hat alle Gegner ausgelöscht.'
    : 'Deine Siedlung wurde dem Erdboden gleichgemacht.';
  // The whole match as one picture, then the totals underneath it. Both come
  // from ui_stats.js, so the end screen and the statistics screen can never
  // disagree about what happened.
  Stats.hover = -1;
  document.getElementById('endLegend').innerHTML = statsLegendHtml('score');
  document.getElementById('endStats').innerHTML = statsSummaryHtml();
  document.getElementById('endModal').style.display = 'flex';
  statsRenderChart('endChart', 'score', 220);      // needs the box to be laid out
  if (Net.mode === 'net') netLeave();
}

// ---------------------------------------------------------------------------
function cleanupDead() {
  let n = 0;
  for (let i = 0; i < G.units.length; i++) {
    const u = G.units[i];
    if (u.dead) { if (!u.garrisoned) G.unitById.delete(u.id); continue; }
    G.units[n++] = u;
  }
  G.units.length = n;

  n = 0;
  for (let i = 0; i < G.buildings.length; i++) {
    const b = G.buildings[i];
    if (b.dead) { G.buildingById.delete(b.id); continue; }
    G.buildings[n++] = b;
  }
  G.buildings.length = n;

  for (const k of Array.from(G.selection)) {
    if (!fromSelKey(k)) { G.selection.delete(k); G.dirtySelection = true; }
  }
}

// ---------------------------------------------------------------------------
// Frame loop. Rendering runs free; the simulation advances in fixed steps only,
// and in a network match only as far as the received turn packets allow.
// ---------------------------------------------------------------------------
let lastT = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const rawDt = Math.min(0.25, (now - lastT) / 1000 || 0.016);
  lastT = now;

  if (!G.world) return;
  resizeCanvas();          // cheap no-op unless the layout actually changed
  updateCamera(rawDt);

  if (G.running && !G.paused) {
    // singleplayer fast-forward runs MORE ticks, never a longer dt -- a variable
    // dt would make the simulation frame-rate dependent and break lockstep
    const speed = Net.mode === 'local' ? G.speed : 1;
    G.accumulator += rawDt * speed;

    const maxSteps = Net.mode === 'local' ? 4 * speed : 8;   // catch-up allowance
    let steps = 0;
    const t0 = performance.now();
    while (G.accumulator >= TICK_DT && steps < maxSteps) {
      if (!canSimulateTick(G.tick)) { Net.waiting = true; break; }
      Net.waiting = false;
      simTick(TICK_DT);
      G.accumulator -= TICK_DT;
      steps++;
      if (!G.running) break;
    }
    G.simMsAvg = G.simMsAvg * 0.9 + (performance.now() - t0) * 0.1;
    // don't bank unbounded time while stalled on the network or a hidden tab
    if (G.accumulator > 0.5) G.accumulator = 0.5;
  } else {
    rebuildHash();
  }

  render(rawDt);
  statsFrame(rawDt);

  G.uiTimer -= rawDt;
  if (G.uiTimer <= 0 || G.dirtySelection) {
    G.uiTimer = 0.12;
    updateTopBar();
    updateSelectionPanel();
    renderCommandCard();
    renderMinimap();
    updateNetStatus();
    G.dirtySelection = false;
  }
}

// Minimap pixel buffer, sized to the map grid.
function prepareMinimap(size) {
  G.mmBuffer = document.createElement('canvas');
  G.mmBuffer.width = size;
  G.mmBuffer.height = size;
  G.mmImage = G.mmBuffer.getContext('2d').createImageData(size, size);
}

// ---------------------------------------------------------------------------
function boot() {
  G.canvas = document.getElementById('main');
  G.ctx = G.canvas.getContext('2d');
  G.minimap = document.getElementById('minimap');
  G.mmCtx = G.minimap.getContext('2d');
  resizeCanvas();
  window.addEventListener('resize', resizeCanvas);

  G.onHotkey = uiHotkey;
  loadBuildingSprites();
  loadUnitSprites();
  loadBeastSprites();
  loadTreeSprites();
  loadGroundTextures();
  bindInput();
  bindResourceTips();
  bindMenu();
  bindStats();
  bindGameMenu();

  requestAnimationFrame(frame);
}

window.addEventListener('DOMContentLoaded', boot);
