// ---------------------------------------------------------------------------
// net.js - lockstep networking client
//
// Model: every client runs the identical simulation; only commands travel.
// The server is a pure relay + clock. It collects the commands that arrive
// during a turn and broadcasts them as one packet; a client may simulate the
// ticks of turn N only once it has received packet N. Because the server is
// the single collector, every client receives the same commands in the same
// order at the same turn -- which is what keeps the simulations identical.
//
// Singleplayer runs the exact same machinery with a local driver, so the code
// path that matters is exercised in every match, not only online ones.
// ---------------------------------------------------------------------------
'use strict';

const TICK_MS = 50;                 // simulation step: 20 Hz
const TICK_DT = TICK_MS / 1000;
const TICKS_PER_TURN = 3;           // one turn = 150 ms
const HASH_EVERY_TURNS = 20;        // desync check roughly every 3 s

const Net = {
  mode: 'local',                    // 'local' | 'net'
  ws: null,
  connected: false,
  slot: 0,                          // which player this client controls
  players: [],                      // [{slot, name, ai}]
  code: null,
  isHost: false,

  turn: 0,                          // next turn awaiting commands
  turnCmds: new Map(),              // turn -> command array
  localQueue: [],                   // commands raised since the last flush
  waiting: false,                   // true while stalled on a missing packet
  behind: 0,                        // how many turns we lag the server
  latency: 0,
  desynced: false,

  onLobby: null,
  onStart: null,
  onError: null,
  onEnd: null,
  onChat: null,
};

// ---------------------------------------------------------------------------
// Command submission -- called by input/UI, never executed immediately
// ---------------------------------------------------------------------------
function submitCommand(cmd) {
  cmd.p = Net.slot;
  if (Net.mode === 'local') {
    // the local driver replays this queue at the next turn boundary
    Net.localQueue.push(cmd);
  } else if (Net.connected) {
    // online the command comes back to us inside a turn packet, so keeping a
    // local copy would execute it twice (and leak the queue forever)
    netSend({ t: 'cmd', cmd });
  } else {
    G.toast('Keine Verbindung — Befehl verworfen', true);
  }
}

// ---------------------------------------------------------------------------
// Turn gating
// ---------------------------------------------------------------------------
function turnOfTick(tick) { return Math.floor(tick / TICKS_PER_TURN); }

function canSimulateTick(tick) {
  if (Net.mode === 'local') return true;
  return Net.turnCmds.has(turnOfTick(tick));
}

// Called at the start of every tick, before the world is stepped.
function beginTick(tick) {
  if (tick % TICKS_PER_TURN !== 0) return;
  const turn = turnOfTick(tick);

  if (Net.mode === 'local') {
    // local driver: whatever was raised during the previous turn runs now
    const cmds = Net.localQueue;
    Net.localQueue = [];
    for (const c of cmds) executeCommand(c);
  } else {
    const cmds = Net.turnCmds.get(turn) || [];
    for (const c of cmds) executeCommand(c);
    Net.turnCmds.delete(turn - 4);          // keep the map small
    if (turn > 0 && turn % HASH_EVERY_TURNS === 0) {
      netSend({ t: 'hash', turn, hash: stateHash() });
    }
  }
}

// ---------------------------------------------------------------------------
// Deterministic state fingerprint (FNV-1a over the parts that matter).
// Two clients that disagree here have already diverged.
// ---------------------------------------------------------------------------
function stateHash() {
  let h = 2166136261;
  const mix = (v) => { h ^= (v | 0); h = Math.imul(h, 16777619); };
  mix(G.tick);
  mix(G.units.length);
  mix(G.buildings.length);
  mix(G.nextId);
  for (const u of G.units) {
    mix(u.id);
    mix(u.x * 512);
    mix(u.y * 512);
    mix(u.hp * 16);
    mix(u.order.type.charCodeAt(0) + (u.order.type.length << 8));
  }
  for (const b of G.buildings) {
    mix(b.id); mix(b.hp * 16); mix(b.queue.length); mix(b.complete ? 1 : 0);
    mix(b.buildProgress * 4096);
  }
  for (const p of G.players) {
    mix(p.age);
    for (const r of RES) mix(p.res[r] * 16);
  }
  for (const n of G.nodes) if (!n.dead) { mix(n.id); mix(n.amount * 16); }
  return h >>> 0;
}

// ---------------------------------------------------------------------------
// Transport
// ---------------------------------------------------------------------------
function netSend(msg) {
  if (Net.ws && Net.ws.readyState === 1) Net.ws.send(JSON.stringify(msg));
}

function netConnect() {
  return new Promise((resolve, reject) => {
    if (Net.connected) return resolve();
    const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${proto}//${location.host}`);
    Net.ws = ws;
    const timer = setTimeout(() => { try { ws.close(); } catch (e) {} reject(new Error('Zeitüberschreitung')); }, 8000);
    ws.onopen = () => { clearTimeout(timer); Net.connected = true; resolve(); };
    ws.onerror = () => { clearTimeout(timer); reject(new Error('Verbindung fehlgeschlagen')); };
    ws.onclose = () => {
      Net.connected = false;
      if (Net.mode === 'net' && G.running) {
        G.toast('Verbindung zum Server verloren', true);
        G.paused = true;
      }
    };
    ws.onmessage = (ev) => {
      let msg;
      try { msg = JSON.parse(ev.data); } catch (e) { return; }
      handleMessage(msg);
    };
  });
}

function handleMessage(msg) {
  switch (msg.t) {
    case 'lobby':
      Net.code = msg.code;
      Net.slot = msg.you;
      Net.isHost = msg.host === msg.you;
      Net.players = msg.players;
      if (Net.onLobby) Net.onLobby(msg);
      break;

    case 'start':
      Net.mode = 'net';
      Net.slot = msg.you;
      Net.players = msg.players;
      Net.turn = 0;
      Net.turnCmds = new Map();
      Net.localQueue = [];
      Net.desynced = false;
      if (Net.onStart) Net.onStart(msg);
      break;

    case 'turn':
      Net.turnCmds.set(msg.n, msg.cmds || []);
      Net.behind = msg.n - turnOfTick(G.tick || 0);
      break;

    case 'desync':
      Net.desynced = true;
      G.toast('Desynchronisation erkannt — das Spiel läuft auseinander', true);
      break;

    case 'left':
      G.toast(`${msg.name} hat das Spiel verlassen`, true);
      if (Net.onLobby) Net.onLobby(msg);
      break;

    case 'chat':
      if (Net.onChat) Net.onChat(msg);
      break;

    case 'error':
      if (Net.onError) Net.onError(msg.msg);
      else G.toast(msg.msg, true);
      break;

    default:
      break;
  }
}

// ---------------------------------------------------------------------------
// Lobby actions
// ---------------------------------------------------------------------------
async function netHost(opts) {
  await netConnect();
  netSend({ t: 'create', name: opts.name, size: opts.size, slots: opts.slots, ai: opts.ai });
}
async function netJoin(code, name) {
  await netConnect();
  netSend({ t: 'join', code: String(code).toUpperCase().trim(), name });
}
function netStartMatch() { netSend({ t: 'start' }); }
function netLeave() {
  if (Net.ws) { try { Net.ws.close(); } catch (e) {} }
  Net.ws = null; Net.connected = false; Net.mode = 'local';
}
function netResign() {
  submitCommand({ c: CMD.RESIGN });
}

// Singleplayer: no socket at all, the local driver takes over.
function netLocal(slot) {
  Net.mode = 'local';
  Net.slot = slot || 0;
  Net.turn = 0;
  Net.turnCmds = new Map();
  Net.localQueue = [];
  Net.waiting = false;
  Net.desynced = false;
}
