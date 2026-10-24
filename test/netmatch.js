// ---------------------------------------------------------------------------
// netmatch.js - end-to-end test of the actual multiplayer stack.
//
// Boots the real server, connects two real WebSocket clients, each running the
// real simulation, plays a scripted match through the real turn protocol, and
// checks that both clients end on the same state hash.
//
// This covers what the pure determinism test cannot: lobby handling, slot
// assignment, seed distribution, turn gating, command ownership stamping and
// the server's desync detector.
// ---------------------------------------------------------------------------
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { spawn } = require('child_process');
const WebSocket = require('ws');

const root = path.join(__dirname, '..');
const PORT = process.env.PORT || 8123;
const SRC = ['utils.js', 'content_res.js',
  'content_build_core.js', 'content_build_infra.js', 'content_build_housing.js',
  'content_build_food.js', 'content_build_raw.js', 'content_build_craft.js',
  'content_build_water.js', 'content_build_culture.js', 'content_build_military.js',
  'content_unit.js', 'world.js',
  'entities_core.js', 'entities_player.js', 'entities_stats.js', 'entities_spawn.js',
  'entities_movement.js', 'entities_gather.js', 'entities_build.js', 'entities_combat.js',
  'entities_unit.js', 'entities_building.js', 'entities_research.js', 'stats_history.js',
  'production.js', 'commands.js', 'ai.js'];
const TICKS_PER_TURN = 3;
const TICK_DT = 0.05;

// The client simulation harness, minus rendering and the browser transport.
const HARNESS = fs.readFileSync(path.join(__dirname, '_simharness.js'), 'utf8');

function makeSim(label) {
  const ctx = vm.createContext({ console: { log: () => {} }, Math, Date, JSON, performance: { now: () => 0 } });
  for (const f of SRC) {
    vm.runInContext(fs.readFileSync(path.join(root, 'src', f), 'utf8'), ctx, { filename: `${label}:${f}` });
  }
  vm.runInContext(HARNESS, ctx, { filename: `${label}:harness` });
  return ctx;
}

// ---------------------------------------------------------------------------
class Client {
  constructor(label, name) {
    this.label = label;
    this.name = name;
    this.ctx = makeSim(label);
    this.turns = new Map();
    this.tick = 0;
    this.slot = -1;
    this.started = false;
    this.code = null;
    this.hashes = [];
    this.sentCmds = 0;
  }

  connect() {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(`ws://127.0.0.1:${PORT}`);
      this.ws.on('open', resolve);
      this.ws.on('error', reject);
      this.ws.on('message', (raw) => this.onMessage(JSON.parse(raw)));
    });
  }

  send(msg) { this.ws.send(JSON.stringify(msg)); }

  onMessage(msg) {
    switch (msg.t) {
      case 'lobby':
        this.code = msg.code;
        this.slot = msg.you;
        if (this.onLobby) this.onLobby(msg);
        break;
      case 'start':
        this.slot = msg.you;
        this.seed = msg.seed;
        vm.runInContext(
          `startGame({ size: ${msg.size}, seed: ${msg.seed}, players: ${JSON.stringify(msg.players)} });`, this.ctx);
        this.started = true;
        if (this.onStart) this.onStart(msg);
        break;
      case 'turn':
        this.turns.set(msg.n, msg.cmds || []);
        this.advance();
        break;
      case 'desync':
        this.desynced = true;
        break;
      case 'error':
        this.error = msg.msg;
        break;
      default: break;
    }
  }

  // Simulate every turn whose packet has arrived.
  advance() {
    if (!this.started) return;
    for (;;) {
      const turn = Math.floor(this.tick / TICKS_PER_TURN);
      if (!this.turns.has(turn)) break;
      const cmds = this.turns.get(turn);
      vm.runInContext(`TURN_INPUT[${turn}] = ${JSON.stringify(cmds)};`, this.ctx);
      for (let i = 0; i < TICKS_PER_TURN; i++) {
        vm.runInContext(`simTick(${TICK_DT});`, this.ctx);
        this.tick++;
      }
      this.turns.delete(turn);
      if (turn > 0 && turn % 20 === 0) {
        const h = vm.runInContext('stateHash()', this.ctx);
        this.hashes.push([turn, h]);
        this.send({ t: 'hash', turn, hash: h });
      }
    }
  }

  cmd(c) { this.sentCmds++; this.send({ t: 'cmd', cmd: c }); }

  finalHash() { return vm.runInContext('stateHash()', this.ctx); }

  // positions of specific unit ids, for the ownership assertion
  unitPos(ids) {
    return JSON.parse(vm.runInContext(
      'JSON.stringify(' + JSON.stringify(ids) + '.map(function(id){' +
      'var u = G.unitById.get(id); return u && !u.dead ? [u.x, u.y, u.owner] : null; }))', this.ctx));
  }
  summary() {
    return JSON.parse(vm.runInContext(
      'JSON.stringify({tick:G.tick,units:G.units.length,buildings:G.buildings.length,' +
      'done:G.buildings.filter(function(b){return b.complete;}).length,' +
      'popCap:G.players.map(function(p){return p.popCap;}),' +
      'res:G.players.map(function(p){return [p.res.food|0,p.res.wood|0,p.res.gold|0,p.res.stone|0];})})',
      this.ctx));
  }
}

// ---------------------------------------------------------------------------
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const seconds = parseFloat(process.argv[2] || '25');

  console.log(`Netzwerk-Test: echter Server auf Port ${PORT}, zwei echte Clients, ${seconds}s Spielzeit\n`);

  const srv = spawn(process.execPath, [path.join(root, 'server', 'server.js')], {
    env: Object.assign({}, process.env, { PORT: String(PORT) }),
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  const serverLog = [];
  srv.stdout.on('data', (d) => serverLog.push(d.toString().trim()));
  srv.stderr.on('data', (d) => serverLog.push('ERR ' + d.toString().trim()));
  await sleep(700);

  const a = new Client('A', 'Alice');
  const b = new Client('B', 'Bob');
  let failed = null;

  try {
    await a.connect();
    await b.connect();

    // --- lobby ---
    const gotCode = new Promise((res) => { a.onLobby = (m) => res(m.code); });
    a.send({ t: 'create', name: 'Alice', size: 96, slots: 2, ai: null });
    const code = await gotCode;
    console.log(`  Raum eröffnet, Beitrittscode ${code}`);

    const bJoined = new Promise((res) => { b.onLobby = res; });
    b.send({ t: 'join', code, name: 'Bob' });
    const lob = await bJoined;
    console.log(`  Bob beigetreten als Slot ${lob.you} (${lob.players.length} Spieler in der Lobby)`);
    if (a.slot !== 0 || b.slot !== 1) throw new Error(`falsche Slot-Vergabe: ${a.slot}/${b.slot}`);

    // --- start ---
    const started = Promise.all([
      new Promise((res) => { a.onStart = res; }),
      new Promise((res) => { b.onStart = res; }),
    ]);
    a.send({ t: 'start' });
    const [sa, sb] = await started;
    if (sa.seed !== sb.seed) throw new Error(`unterschiedlicher Seed: ${sa.seed} vs ${sb.seed}`);
    console.log(`  Partie gestartet, gemeinsamer Seed ${sa.seed}, Karte ${sa.size}\n`);

    // --- scripted play from both sides ---
    const t0 = Date.now();
    let round = 0;
    let hijackAttempts = 0;
    while ((Date.now() - t0) / 1000 < seconds) {
      await sleep(500);
      round++;
      // Alice: economy. Bob: army + movement. Ids are deterministic per slot.
      if (round % 2 === 0) {
        a.cmd({ c: 'tr', b: 1, t: 'villager' });
        b.cmd({ c: 'tr', b: 7, t: 'villager' });
      }
      if (round % 6 === 0) {
        a.cmd({ c: 'mv', u: [2, 3], x: 20 + (round % 40), y: 25 + (round % 30) });
        b.cmd({ c: 'mv', u: [8, 9], x: 60 - (round % 30), y: 55 + (round % 20) });
      }
      // Houses raise the population cap, but a builder needs ~25 s undisturbed.
      // Spacing these out is what lets villagers actually get produced.
      if (round === 2 || round === 60) {
        a.cmd({ c: 'bd', u: [4, 5], t: 'house', x: 22 + round, y: 22 });
        b.cmd({ c: 'bd', u: [10, 11], t: 'house', x: 60 - round, y: 60 });
      }
      if (round % 7 === 0) {
        // deliberately try to command the OTHER player's units -- the server
        // stamps ownership, so this must have no effect at all
        a.cmd({ c: 'mv', u: [8, 9, 10], x: 5, y: 5 });
        hijackAttempts++;
      }
    }

    await sleep(1200);   // let the last turns land

    // --- compare ---
    const ha = a.finalHash(), hb = b.finalHash();
    const sumA = a.summary(), sumB = b.summary();
    console.log(`  Client A: Tick ${sumA.tick}, ${sumA.units} Einheiten, ${sumA.buildings} Gebäude (${sumA.done} fertig), Hash ${ha}`);
    console.log(`  Client B: Tick ${sumB.tick}, ${sumB.units} Einheiten, ${sumB.buildings} Gebäude (${sumB.done} fertig), Hash ${hb}`);
    console.log(`  Befehle gesendet: A ${a.sentCmds}, B ${b.sentCmds}`);
    // The build chain is what this asserts: a house command has to travel through
    // the server, be executed on both clients, get built, and raise the pop cap.
    // Unit production depends on how long the run is, so it is only reported.
    const unitsMade = sumA.units - 10;   // both sides started with 5 units each
    const capGrew = sumA.popCap.some((c) => c > 5);
    console.log(`  Bevölkerungsgrenzen: ${JSON.stringify(sumA.popCap)}, neue Einheiten: ${unitsMade}`);

    // both clients report hashes for the same turns; compare the overlap
    const mapB = new Map(b.hashes);
    let compared = 0, mismatch = -1;
    for (const [turn, h] of a.hashes) {
      if (!mapB.has(turn)) continue;
      compared++;
      if (mapB.get(turn) !== h && mismatch < 0) mismatch = turn;
    }
    console.log(`  gemeinsame Prüfpunkte: ${compared}`);

    // Ownership: Alice repeatedly ordered Bob's units to the map corner (5,5).
    // The server rewrites the owner, so those units must have ignored her.
    const hijacked = b.unitPos([8, 9, 10]).filter((p) => p && p[0] < 12 && p[1] < 12);
    console.log(`  Übernahmeversuche auf fremde Einheiten: ${hijackAttempts}, davon erfolgreich: ${hijacked.length}`);

    if (hijacked.length > 0) failed = 'fremde Einheiten liessen sich fernsteuern';
    else if (hijackAttempts === 0) failed = 'Besitz-Test lief gar nicht';
    else if (sumA.done < 3) failed = `kein Gebäude fertiggestellt (${sumA.done})`;
    else if (!capGrew) failed = 'Hausbau hat die Bevölkerungsgrenze nicht erhöht';
    else if (a.desynced || b.desynced) failed = 'Server hat einen Desync gemeldet';
    else if (mismatch >= 0) failed = `Hash-Unterschied ab Turn ${mismatch}`;
    else if (compared === 0) failed = 'keine gemeinsamen Prüfpunkte — lief die Simulation überhaupt?';
    else if (sumA.tick < 100) failed = `zu wenige Ticks simuliert (${sumA.tick})`;
  } catch (e) {
    failed = e.message;
  } finally {
    try { a.ws.close(); b.ws.close(); } catch (e) {}
    await sleep(300);
    srv.kill();
  }

  console.log('\n--- Server-Log ---');
  for (const l of serverLog) if (l) console.log('  ' + l);

  console.log('');
  if (failed) { console.log('FEHLGESCHLAGEN: ' + failed); process.exit(1); }
  console.log('BESTANDEN: beide Clients blieben über die gesamte Partie synchron.');
  process.exit(0);
}

main().catch((e) => { console.error(e); process.exit(1); });
