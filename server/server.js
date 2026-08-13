// ---------------------------------------------------------------------------
// server.js - static host + lockstep relay
//
// The server deliberately knows nothing about the game rules. It hands out a
// seed, keeps a turn clock, and rebroadcasts the commands it received during
// each turn. Because it is the single point where commands are ordered, every
// client replays the same commands at the same turn -- which is all a lockstep
// simulation needs to stay in sync.
// ---------------------------------------------------------------------------
'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');
const zlib = require('zlib');
const { WebSocketServer } = require('ws');

const PORT = process.env.PORT || 8130;
const ROOT = path.join(__dirname, '..');
const PUBLIC_DIR = path.join(ROOT, 'public');

const TURN_MS = 150;             // must match TICKS_PER_TURN * TICK_MS on the client
const MAX_ROOM_IDLE_MS = 30 * 60 * 1000;
const HASH_HISTORY = 40;

// ---------------------------------------------------------------------------
// Static files
//
// Everything used to go out as `no-cache` with no validator, which is the
// worst of both worlds: the browser asked on every reload *and* got the whole
// body back, twenty megabytes of sprites at a time. Every response now carries
// an ETag, so an unchanged file costs a 304 and no bytes -- and anything
// build.js stamped with a content hash (`?v=`) is `immutable`, which the
// browser keeps without asking at all.
// ---------------------------------------------------------------------------
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml',
  '.webp': 'image/webp', '.avif': 'image/avif',
  '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json',
};

// Sprites are already compressed; deflating a WebP only burns CPU to make it
// marginally bigger.
const COMPRESSIBLE = new Set(['.html', '.js', '.css', '.json', '.svg', '.webmanifest']);
const COMPRESS_MIN = 1024;

// The bundle is four hundred kilobytes and every player asks for it, so this
// is the one place the server would actually feel the load. The compressed
// copy is kept until the file changes underneath it.
const zcache = new Map();

function compressed(full, key, buf, enc) {
  const ck = full + '|' + enc;
  const hit = zcache.get(ck);
  if (hit && hit.key === key) return hit.buf;
  const out = enc === 'br'
    ? zlib.brotliCompressSync(buf, { params: {
        [zlib.constants.BROTLI_PARAM_QUALITY]: 5,
        [zlib.constants.BROTLI_PARAM_SIZE_HINT]: buf.length } })
    : zlib.gzipSync(buf, { level: 6 });
  zcache.set(ck, { key, buf: out });
  return out;
}

function pickEncoding(req, ext, size) {
  if (!COMPRESSIBLE.has(ext) || size < COMPRESS_MIN) return null;
  const accept = String(req.headers['accept-encoding'] || '');
  if (accept.includes('br')) return 'br';
  if (accept.includes('gzip')) return 'gzip';
  return null;
}

function notFound(res, rel) {
  if (rel === '/index.html') {
    res.writeHead(500, { 'content-type': 'text/plain; charset=utf-8' });
    res.end('public/index.html fehlt — bitte zuerst "npm run build" ausführen.');
    return;
  }
  res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' }).end('Not found');
}

function serveStatic(req, res) {
  const parts = (req.url || '/').split('?');
  let rel = decodeURIComponent(parts[0]);
  const versioned = (parts[1] || '').includes('v=');
  if (rel === '/' || rel === '') rel = '/index.html';
  const full = path.normalize(path.join(PUBLIC_DIR, rel));
  // never serve outside the public directory
  if (!full.startsWith(PUBLIC_DIR)) { res.writeHead(403).end('Forbidden'); return; }

  fs.stat(full, (serr, st) => {
    if (serr || !st.isFile()) { notFound(res, rel); return; }

    const ext = path.extname(full).toLowerCase();
    const enc = pickEncoding(req, ext, st.size);
    // Size and mtime identify the bytes well enough and cost one stat, where
    // hashing the content would mean reading every file on every request. The
    // encoding belongs in the tag too: a gzip body and a plain one are not
    // interchangeable, and a cache that mixed them up would serve garbage.
    const key = st.size + '-' + Math.floor(st.mtimeMs);
    const etag = '"' + key + (enc ? '-' + enc : '') + '"';

    const head = {
      'content-type': MIME[ext] || 'application/octet-stream',
      etag,
      'last-modified': st.mtime.toUTCString(),
      // index.html carries the asset hashes, so it is the one file that must
      // never be held: it is what expires everything else.
      'cache-control': versioned
        ? 'public, max-age=31536000, immutable'
        : (ext === '.html' ? 'no-cache' : 'public, max-age=0, must-revalidate'),
    };
    if (enc) head.vary = 'accept-encoding';

    if (req.headers['if-none-match'] === etag) { res.writeHead(304, head).end(); return; }

    fs.readFile(full, (err, buf) => {
      if (err) { notFound(res, rel); return; }
      const body = enc ? compressed(full, key, buf, enc) : buf;
      if (enc) head['content-encoding'] = enc;
      head['content-length'] = body.length;
      res.writeHead(200, head);
      if (req.method === 'HEAD') res.end(); else res.end(body);
    });
  });
}

const server = http.createServer(serveStatic);
const wss = new WebSocketServer({ server });

// ---------------------------------------------------------------------------
// Rooms
// ---------------------------------------------------------------------------
const rooms = new Map();

const CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';   // no I/O/0/1
function makeCode() {
  let code;
  do {
    code = '';
    for (let i = 0; i < 5; i++) code += CODE_ALPHABET[(Math.random() * CODE_ALPHABET.length) | 0];
  } while (rooms.has(code));
  return code;
}

function send(ws, msg) {
  if (ws.readyState === 1) ws.send(JSON.stringify(msg));
}
function broadcast(room, msg) {
  const s = JSON.stringify(msg);
  for (const c of room.clients) if (c.ws.readyState === 1) c.ws.send(s);
}

function lobbyState(room) {
  return {
    t: 'lobby',
    code: room.code,
    host: 0,
    slots: room.slots,
    players: room.clients.map((c, i) => ({ slot: i, name: c.name, ai: null })),
  };
}

function sendLobby(room) {
  for (let i = 0; i < room.clients.length; i++) {
    send(room.clients[i].ws, Object.assign(lobbyState(room), { you: i }));
  }
}

// The full slot list: humans first (their index is their slot), then the bot.
function matchPlayers(room) {
  const list = room.clients.map((c, i) => ({ slot: i, name: c.name, ai: null }));
  if (room.ai) list.push({ slot: list.length, name: 'Bot', ai: room.ai });
  return list;
}

function startRoom(room) {
  if (room.started) return;
  room.started = true;
  room.seed = (Math.random() * 0x7fffffff) | 0;
  room.turn = 0;
  room.pending = [];
  room.hashes = new Map();
  const players = matchPlayers(room);

  for (let i = 0; i < room.clients.length; i++) {
    send(room.clients[i].ws, {
      t: 'start', seed: room.seed, size: room.size,
      players, you: i, turnMs: TURN_MS,
    });
  }

  // Turn clock: broadcast everything collected during the last interval.
  room.timer = setInterval(() => {
    const cmds = room.pending;
    room.pending = [];
    broadcast(room, { t: 'turn', n: room.turn, cmds });
    room.turn++;
  }, TURN_MS);

  log(`room ${room.code}: match started, seed ${room.seed}, ${players.length} players`);
}

function closeRoom(room, reason) {
  if (room.timer) clearInterval(room.timer);
  rooms.delete(room.code);
  log(`room ${room.code}: closed (${reason})`);
}

// ---------------------------------------------------------------------------
// Desync detection: clients report a state fingerprint every N turns.
// ---------------------------------------------------------------------------
function recordHash(room, client, turn, hash) {
  let entry = room.hashes.get(turn);
  if (!entry) {
    entry = { hash, reporters: 1 };
    room.hashes.set(turn, entry);
    if (room.hashes.size > HASH_HISTORY) {
      const oldest = Math.min(...room.hashes.keys());
      room.hashes.delete(oldest);
    }
    return;
  }
  entry.reporters++;
  if (entry.hash !== hash) {
    log(`room ${room.code}: DESYNC at turn ${turn} (${entry.hash} vs ${hash}, slot ${client.slot})`);
    broadcast(room, { t: 'desync', turn });
    room.hashes.delete(turn);
  }
}

// ---------------------------------------------------------------------------
// Connection handling
// ---------------------------------------------------------------------------
wss.on('connection', (ws, req) => {
  const client = { ws, name: 'Spieler', room: null, slot: -1 };
  ws.isAlive = true;
  ws.on('pong', () => { ws.isAlive = true; });

  ws.on('message', (raw) => {
    let msg;
    try { msg = JSON.parse(raw); } catch (e) { return; }
    if (!msg || typeof msg.t !== 'string') return;

    switch (msg.t) {
      case 'create': {
        if (client.room) return;
        const code = makeCode();
        const room = {
          code,
          clients: [client],
          slots: Math.min(4, Math.max(2, parseInt(msg.slots, 10) || 2)),
          size: Math.min(160, Math.max(64, parseInt(msg.size, 10) || 112)),
          ai: typeof msg.ai === 'string' && msg.ai ? msg.ai : null,
          started: false, turn: 0, pending: [], hashes: new Map(),
          created: Date.now(), timer: null,
        };
        rooms.set(code, room);
        client.room = room;
        client.slot = 0;
        client.name = sanitizeName(msg.name);
        sendLobby(room);
        log(`room ${code}: created by ${client.name} (${room.slots} slots, map ${room.size})`);
        break;
      }

      case 'join': {
        if (client.room) return;
        const room = rooms.get(String(msg.code || '').toUpperCase());
        if (!room) { send(ws, { t: 'error', msg: 'Kein Spiel mit diesem Code gefunden.' }); return; }
        if (room.started) { send(ws, { t: 'error', msg: 'Diese Partie läuft bereits.' }); return; }
        if (room.clients.length >= room.slots) { send(ws, { t: 'error', msg: 'Das Spiel ist voll.' }); return; }
        client.room = room;
        client.slot = room.clients.length;
        client.name = sanitizeName(msg.name);
        room.clients.push(client);
        sendLobby(room);
        log(`room ${room.code}: ${client.name} joined (${room.clients.length}/${room.slots})`);
        break;
      }

      case 'start': {
        const room = client.room;
        if (!room || room.started) return;
        if (room.clients[0] !== client) {
          send(ws, { t: 'error', msg: 'Nur der Host kann die Partie starten.' });
          return;
        }
        if (room.clients.length < 2 && !room.ai) {
          send(ws, { t: 'error', msg: 'Es fehlt noch mindestens ein Mitspieler oder ein Bot.' });
          return;
        }
        startRoom(room);
        break;
      }

      case 'cmd': {
        const room = client.room;
        if (!room || !room.started || !msg.cmd) return;
        // Ownership is stamped here, never trusted from the sender: a client
        // can only ever command its own slot.
        const cmd = msg.cmd;
        cmd.p = client.slot;
        room.pending.push(cmd);
        break;
      }

      case 'hash': {
        const room = client.room;
        if (room && room.started) recordHash(room, client, msg.turn, msg.hash);
        break;
      }

      case 'chat': {
        const room = client.room;
        if (room) broadcast(room, { t: 'chat', name: client.name, text: String(msg.text || '').slice(0, 200) });
        break;
      }

      default:
        break;
    }
  });

  ws.on('close', () => {
    const room = client.room;
    if (!room) return;
    const idx = room.clients.indexOf(client);
    if (idx >= 0) room.clients.splice(idx, 1);

    if (room.started) {
      // A departing player resigns; the match continues for everyone else.
      room.pending.push({ c: 'rq', p: client.slot });
      broadcast(room, { t: 'left', name: client.name, slot: client.slot });
      if (room.clients.length === 0) closeRoom(room, 'empty');
    } else if (room.clients.length === 0) {
      closeRoom(room, 'empty lobby');
    } else {
      // re-index the remaining lobby members
      room.clients.forEach((c, i) => { c.slot = i; });
      sendLobby(room);
    }
  });
});

function sanitizeName(n) {
  // strip control characters and angle brackets: names are rendered as text
  // on other clients, so nothing markup-ish can get through
  const s = String(n || '').replace(/[ -<>]/g, '').trim().slice(0, 16);
  return s || 'Spieler';
}

function log(msg) {
  console.log(`[${new Date().toISOString().slice(11, 19)}] ${msg}`);
}

// drop dead sockets
setInterval(() => {
  wss.clients.forEach((ws) => {
    if (!ws.isAlive) return ws.terminate();
    ws.isAlive = false;
    ws.ping();
  });
  for (const room of Array.from(rooms.values())) {
    if (Date.now() - room.created > MAX_ROOM_IDLE_MS) closeRoom(room, 'expired');
  }
}, 30000);

server.listen(PORT, () => {
  log(`Age of Kingdoms läuft auf http://localhost:${PORT}`);
  if (!fs.existsSync(path.join(PUBLIC_DIR, 'index.html'))) {
    log('WARNUNG: public/index.html fehlt — bitte "npm run build" ausführen.');
  }
});
