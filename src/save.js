// ---------------------------------------------------------------------------
// save.js - savegames
//
// What a savegame does NOT contain is the interesting part: the map. Terrain,
// forests, deposits and start positions all fall out of the seed, and
// `generateMap` is bit-deterministic because lockstep already demands it. A
// save therefore stores the seed plus everything that happened on top of the
// generated map -- entities, players, roads, the nodes that were touched -- and
// loading means "generate the same map again, then put the match back on it".
//
// Two things need care:
//   * `def` is a reference into the content tables and must never be written
//     out; it is re-attached from `type` on load.
//   * the RNG carries one word of state. Saving the seed alone would restart
//     the stream from the beginning, so `U.makeRng` exposes that word.
//
// Only singleplayer can be saved. In a network match the state lives on every
// client at once; restoring one of them alone would desync the rest.
// ---------------------------------------------------------------------------
'use strict';

const SAVE_VERSION = 1;
const SAVE_KEY = 'aok.save.';
const SAVE_SLOTS = ['quick', '1', '2', '3'];
const SAVE_SLOT_NAMES = { quick: 'Schnellspeicher', 1: 'Platz 1', 2: 'Platz 2', 3: 'Platz 3' };

// Fields that must not be copied verbatim: object references into the content
// tables, or references to other entities that are restored by id instead.
const SKIP_FIELDS = { def: 1, kind: 1, fog: 1, garrison: 1, lastAttacker: 1, path: 1 };

// ---------------------------------------------------------------------------
// Packing helpers
// ---------------------------------------------------------------------------

// Copies the plain data of an entity. Deliberately generic: production.js and
// entities.js add fields over time (`prog`, `status`, `residents`, …) and a
// hand-written field list would quietly drop the newest one.
function packEntity(e) {
  const o = {};
  for (const k in e) {
    if (SKIP_FIELDS[k]) continue;
    const v = e[k];
    if (v === undefined || typeof v === 'function') continue;
    o[k] = v;
  }
  return o;
}

function unpackEntity(o, into) {
  for (const k in o) into[k] = o[k];
  return into;
}

// A path is a list of {x,y}; flattened it costs about a third of the bytes.
function packPath(path) {
  if (!path || !path.length) return null;
  const out = new Array(path.length * 2);
  for (let i = 0; i < path.length; i++) { out[i * 2] = path[i].x; out[i * 2 + 1] = path[i].y; }
  return out;
}
function unpackPath(flat) {
  if (!flat || !flat.length) return null;
  const out = new Array(flat.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = { x: flat[i * 2], y: flat[i * 2 + 1] };
  return out;
}

// A projectile in flight carries the `def` of whatever fired it, because the
// damage it deals is only resolved on impact. That is a reference into the
// content tables again -- except for tower arrows, which use a small literal.
function packDef(def) {
  if (!def) return null;
  for (const k in UNITS) if (UNITS[k] === def) return { u: k };
  for (const k in BUILDINGS) if (BUILDINGS[k] === def) return { b: k };
  return { lit: def };
}
function unpackDef(o) {
  if (!o) return null;
  if (o.u) return UNITS[o.u];
  if (o.b) return BUILDINGS[o.b];
  return o.lit;
}

// Explored fog is one byte per tile and mostly uniform, so run lengths shrink
// it by two orders of magnitude. The runs alternate, starting with zeros.
function packRuns(arr) {
  const out = [];
  let cur = 0, run = 0;
  for (let i = 0; i < arr.length; i++) {
    const v = arr[i] ? 1 : 0;
    if (v === cur) { run++; continue; }
    out.push(run); cur = v; run = 1;
  }
  out.push(run);
  return out;
}
function unpackRuns(runs, arr) {
  let i = 0, v = 0;
  for (const run of runs) {
    if (v) arr.fill(1, i, i + run);
    i += run;
    v = v ? 0 : 1;
  }
  return arr;
}

// ---------------------------------------------------------------------------
// Writing
// ---------------------------------------------------------------------------
function serializeGame(label) {
  const size = G.setup.size;

  // Garrisoned units are flagged dead and live inside the building rather than
  // in G.units, so they have to be collected separately or the garrison would
  // be empty after loading.
  const units = [];
  const packUnit = (u) => {
    const o = packEntity(u);
    o.path = packPath(u.path);
    o.la = u.lastAttacker ? { k: u.lastAttacker.kind, i: u.lastAttacker.id } : null;
    return o;
  };
  for (const u of G.units) units.push(packUnit(u));
  for (const b of G.buildings) for (const g of b.garrison) units.push(packUnit(g));

  const buildings = G.buildings.map((b) => {
    const o = packEntity(b);
    o.garrison = b.garrison.map((g) => g.id);
    return o;
  });

  // Only nodes that differ from what the generator produced.
  const nodes = [];
  for (let i = 0; i < G.nodes.length; i++) {
    const n = G.nodes[i];
    const home = G.nodeHome[i];
    if (!n.dead && n.amount === n.maxAmount && !n.gatherers && n.y * size + n.x === home) continue;
    nodes.push([i, n.x, n.y, n.amount, n.dead ? 1 : 0, n.gatherers || 0]);
  }

  const roads = [];
  for (let i = 0; i < G.world.road.length; i++) if (G.world.road[i]) roads.push(i, G.world.road[i]);

  return {
    v: SAVE_VERSION,
    label: label || '',
    at: Date.now(),
    setup: G.setup,
    meta: {
      tick: G.tick, time: G.time, size,
      players: G.players.map((p) => ({ name: p.name, color: p.color, age: p.age, defeated: p.defeated })),
      humanId: G.humanId,
    },
    g: {
      tick: G.tick, time: G.time, nextId: G.nextId, seed: G.seed,
      rng: G.rng.state(), gameOver: G.gameOver, speed: G.speed,
      revealAll: G.revealAll, animalTimer: G.animalTimer, fogTimer: G.fogTimer,
      prodTimer: G.prodTimer, netTimer: G.netTimer,
    },
    players: G.players.map(packEntity),
    fog: G.players.map((p) => packRuns(p.fog.explored)),
    ais: G.ais.map((ai) => ({
      playerId: ai.playerId, difficulty: ai.difficultyName,
      t: ai.t, threatT: ai.threatT, home: ai.home,
      attackTimer: ai.attackTimer, scouted: ai.scouted,
    })),
    units, buildings, nodes, roads,
    // Arrows already in the air still owe their damage; dropping them would
    // let a volley evaporate across a save.
    projectiles: G.projectiles.map((pr) => {
      const o = {};
      for (const k in pr) if (k !== 'srcDef') o[k] = pr[k];
      o.srcDef = packDef(pr.srcDef);
      return o;
    }),
    // The chart is part of the match, not of the session: a savegame that
    // dropped it would reopen with an empty statistics screen.
    hist: G.history,
    view: { wx: Cam.wx, wy: Cam.wy, zoom: Cam.zoom },
    groups: Input.groups,
    selection: Array.from(G.selection),
  };
}

// ---------------------------------------------------------------------------
// Reading
// ---------------------------------------------------------------------------
function applySave(save) {
  if (!save || save.v !== SAVE_VERSION) throw new Error('Unbekanntes Speicherformat');

  // Same seed, same map. Everything below is layered on top of it.
  setupMatch({ size: save.setup.size, seed: save.setup.seed, players: save.setup.players, mySlot: save.setup.mySlot });

  // --- players (the freshly made Fog object stays, its content is restored) --
  for (let i = 0; i < save.players.length; i++) {
    const p = G.players[i];
    unpackEntity(save.players[i], p);
    if (save.fog[i]) unpackRuns(save.fog[i], p.fog.explored);
  }

  // --- roads and touched resource nodes -----------------------------------
  for (let i = 0; i < save.roads.length; i += 2) G.world.road[save.roads[i]] = save.roads[i + 1];
  // Two passes: an animal may have wandered onto the tile another animal left,
  // and clearing the old tiles first keeps the result independent of the order
  // the records happen to be in.
  for (const rec of save.nodes) {
    const n = G.nodes[rec[0]];
    if (!n) continue;
    const k = G.world.i(n.x, n.y);
    if (G.world.nodeAt[k] === n.id) G.world.nodeAt[k] = -1;
    if (RESOURCE_NODES[n.type].blocks) G.world.blocked[k] = 0;
  }
  for (const rec of save.nodes) {
    const n = G.nodes[rec[0]];
    if (!n) continue;
    n.x = rec[1]; n.y = rec[2]; n.amount = rec[3]; n.dead = !!rec[4]; n.gatherers = rec[5];
    if (n.dead) continue;
    const k = G.world.i(n.x, n.y);
    G.world.nodeAt[k] = n.id;
    if (RESOURCE_NODES[n.type].blocks) G.world.blocked[k] = 1;
  }

  // --- buildings ----------------------------------------------------------
  for (const s of save.buildings) {
    const b = unpackEntity(s, { kind: 'building', def: BUILDINGS[s.type] });
    b._garrison = s.garrison || [];
    b.garrison = [];
    G.buildings.push(b);
    G.buildingById.set(b.id, b);
    if (!b.def.walkable) G.world.setBlocked(b.x, b.y, b.w, b.h, 1);
    G.world.setBuildingRef(b.x, b.y, b.w, b.h, b.id);
  }

  // --- units --------------------------------------------------------------
  for (const s of save.units) {
    const u = unpackEntity(s, { kind: 'unit', def: UNITS[s.type], lastAttacker: null });
    u.path = unpackPath(s.path);
    delete u.la;
    G.unitById.set(u.id, u);
    if (!u.garrisoned) G.units.push(u);
  }
  // second pass: references between entities, now that every id exists
  for (const s of save.units) {
    const u = G.unitById.get(s.id);
    if (!u || !s.la) continue;
    u.lastAttacker = (s.la.k === 'building' ? G.buildingById : G.unitById).get(s.la.i) || null;
  }
  for (const b of G.buildings) {
    for (const id of b._garrison) {
      const u = G.unitById.get(id);
      if (u) b.garrison.push(u);
    }
    delete b._garrison;
  }

  for (const s of save.projectiles || []) {
    const pr = {};
    for (const k in s) pr[k] = s[k];
    pr.srcDef = unpackDef(s.srcDef);
    G.projectiles.push(pr);
  }

  // --- ai -----------------------------------------------------------------
  G.ais = save.ais.map((s) => {
    const ai = makeAI(s.playerId, s.difficulty);
    ai.t = s.t; ai.threatT = s.threatT; ai.home = s.home;
    ai.attackTimer = s.attackTimer; ai.scouted = s.scouted;
    return ai;
  });

  // --- clock, randomness, derived state -----------------------------------
  G.tick = save.g.tick; G.time = save.g.time; G.nextId = save.g.nextId;
  G.gameOver = save.g.gameOver; G.speed = save.g.speed || 1;
  G.revealAll = !!save.g.revealAll;
  G.animalTimer = save.g.animalTimer; G.fogTimer = save.g.fogTimer;
  G.prodTimer = save.g.prodTimer; G.netTimer = save.g.netTimer;
  G.rng.seedState(save.g.rng);

  for (const p of G.players) recomputePop(p);
  rebuildHash();
  updateFog();

  // An older save has no history; it starts recording from where it resumes.
  if (save.hist && save.hist.p && save.hist.p.length === G.players.length) G.history = save.hist;
  else historyInit(G.players.length);

  // --- presentation -------------------------------------------------------
  Cam.wx = save.view.wx; Cam.wy = save.view.wy; Cam.zoom = save.view.zoom;
  clampCam();
  Input.groups = save.groups || {};
  G.selection.clear();
  for (const k of save.selection || []) if (fromSelKey(k)) G.selection.add(k);

  // The local lockstep driver starts a fresh turn at the restored tick; any
  // command queued before loading belongs to a match that no longer exists.
  Net.localQueue = [];
  Net.turnCmds.clear();
  Net.waiting = false;
  G.accumulator = 0;
  G.paused = false;
  G.running = !G.gameOver;
  G.dirtySelection = true;
}

// ---------------------------------------------------------------------------
// Storage
// ---------------------------------------------------------------------------
// Private-mode browsers throw on the mere access, so this stays in a try.
function saveStore() {
  try { return typeof localStorage !== 'undefined' ? localStorage : null; } catch (e) { return null; }
}

function canSaveNow() {
  if (Net.mode === 'net') return 'Online-Partien können nicht gespeichert werden.';
  if (!G.world || !G.setup) return 'Es läuft keine Partie.';
  return null;
}

function writeSave(slot, label) {
  const why = canSaveNow();
  if (why) { G.toast(why, true); return false; }
  const store = saveStore();
  if (!store) { G.toast('Dieser Browser erlaubt kein Speichern.', true); return false; }
  try {
    store.setItem(SAVE_KEY + slot, JSON.stringify(serializeGame(label)));
  } catch (e) {
    G.toast(e && e.name === 'QuotaExceededError'
      ? 'Speicher voll — bitte einen alten Spielstand löschen.'
      : 'Speichern fehlgeschlagen: ' + (e && e.message), true);
    return false;
  }
  G.toast(`Gespeichert: ${SAVE_SLOT_NAMES[slot] || slot}`);
  return true;
}

function readSave(slot) {
  const store = saveStore();
  if (!store) return null;
  let raw = null;
  try { raw = store.getItem(SAVE_KEY + slot); } catch (e) { return null; }
  if (!raw) return null;
  try { return JSON.parse(raw); } catch (e) { return null; }
}

function deleteSave(slot) {
  const store = saveStore();
  if (!store) return;
  try { store.removeItem(SAVE_KEY + slot); } catch (e) {}
}

// Slot list for the menu: {slot, name, save|null}.
function listSaves() {
  return SAVE_SLOTS.map((slot) => {
    const save = readSave(slot);
    return {
      slot,
      name: SAVE_SLOT_NAMES[slot] || slot,
      save: save && save.v === SAVE_VERSION ? save : null,
    };
  });
}

function loadSave(slot) {
  const save = readSave(slot);
  if (!save) { G.toast('Dieser Platz ist leer.', true); return false; }
  return restoreSave(save);
}

// Shared by the slots and by loading a file.
function restoreSave(save) {
  if (Net.mode === 'net') { G.toast('Während einer Online-Partie kann nicht geladen werden.', true); return false; }
  try {
    netLocal(save.setup.mySlot || 0);
    applySave(save);
  } catch (e) {
    G.toast('Spielstand konnte nicht geladen werden: ' + (e && e.message), true);
    return false;
  }
  const el = document.getElementById('endModal');
  if (el) el.style.display = 'none';
  closeMenu();
  closeGameMenu();          // its labels describe the match that just ended
  G.toast(`Spielstand geladen — ${saveTimeLabel(save)}`);
  return true;
}

function saveTimeLabel(save) {
  const t = Math.floor(save.meta.time);
  return `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(t % 60).padStart(2, '0')} Spielzeit`;
}

function saveDateLabel(save) {
  const d = new Date(save.at);
  const p = (n) => String(n).padStart(2, '0');
  return `${p(d.getDate())}.${p(d.getMonth() + 1)}. ${p(d.getHours())}:${p(d.getMinutes())}`;
}

// ---------------------------------------------------------------------------
// File export / import, so a savegame survives a cleared browser store
// ---------------------------------------------------------------------------
function downloadSave() {
  const why = canSaveNow();
  if (why) { G.toast(why, true); return; }
  const save = serializeGame('Datei');
  const blob = new Blob([JSON.stringify(save)], { type: 'application/json' });
  const a = document.createElement('a');
  const d = new Date(save.at);
  const p = (n) => String(n).padStart(2, '0');
  a.href = URL.createObjectURL(blob);
  a.download = `age-of-kingdoms-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}.aok.json`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  G.toast('Spielstand als Datei gesichert');
}

function uploadSave(file) {
  const rd = new FileReader();
  rd.onload = () => {
    let save = null;
    try { save = JSON.parse(String(rd.result)); } catch (e) { save = null; }
    if (!save) { G.toast('Die Datei ist kein Spielstand.', true); return; }
    restoreSave(save);
  };
  rd.readAsText(file);
}

// ---------------------------------------------------------------------------
function quickSave() { writeSave('quick', 'Schnellspeicher'); }
function quickLoad() {
  if (!readSave('quick')) { G.toast('Kein Schnellspeicher vorhanden.', true); return; }
  loadSave('quick');
}
