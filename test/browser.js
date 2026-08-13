// ---------------------------------------------------------------------------
// browser.js - runs the real built client (public/index.html) in Node against a
// minimal DOM, so the browser-only code paths are actually executed: boot(),
// the menu wiring, the command layer, the fixed-timestep loop and the renderer.
//
// It cannot tell you whether the game *looks* right, but it does catch the
// class of bug that otherwise only shows up as a blank page: a missing element
// id, a typo'd function name, an exception inside the frame loop.
// ---------------------------------------------------------------------------
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const root = path.join(__dirname, '..');
const htmlPath = path.join(root, 'public', 'index.html');
if (!fs.existsSync(htmlPath)) {
  console.log('public/index.html fehlt — bitte zuerst "node build.js" ausführen.');
  process.exit(1);
}
const html = fs.readFileSync(htmlPath, 'utf8');

// ---------------------------------------------------------------------------
// A very small DOM: enough for element lookup by id and class, the handful of
// properties the game touches, and event dispatch.
// ---------------------------------------------------------------------------
class El {
  constructor(tag) {
    this.tagName = (tag || 'div').toUpperCase();
    this.children = [];
    this.parentElement = null;
    this.style = {};
    this.dataset = {};
    this.attributes = {};
    this._classes = new Set();
    this._text = '';
    this._listeners = {};
    this.hidden = false;
    this.value = '';
    this.width = 1200; this.height = 700;
    this.clientWidth = 1200; this.clientHeight = 700;
  }
  get className() { return Array.from(this._classes).join(' '); }
  set className(v) { this._classes = new Set(String(v).split(/\s+/).filter(Boolean)); }
  get classList() {
    const s = this._classes;
    return {
      add: (...c) => c.forEach((x) => s.add(x)),
      remove: (...c) => c.forEach((x) => s.delete(x)),
      contains: (c) => s.has(c),
      toggle: (c, on) => (on === undefined ? (s.has(c) ? s.delete(c) : s.add(c)) : (on ? s.add(c) : s.delete(c))),
    };
  }
  get textContent() { return this._text; }
  set textContent(v) { this._text = String(v); this.children.length = 0; }
  get innerHTML() { return this._html || ''; }
  set innerHTML(v) { this._html = String(v); this.children.length = 0; }
  appendChild(c) { c.parentElement = this; this.children.push(c); return c; }
  remove() {
    if (!this.parentElement) return;
    const i = this.parentElement.children.indexOf(this);
    if (i >= 0) this.parentElement.children.splice(i, 1);
  }
  get firstChild() { return this.children[0] || null; }
  getBoundingClientRect() { return { left: 0, top: 0, width: this.width, height: this.height }; }
  addEventListener(type, fn) { (this._listeners[type] = this._listeners[type] || []).push(fn); }
  removeEventListener() {}
  dispatch(type, ev) {
    ev = ev || {};
    ev.type = type;
    ev.target = ev.target || this;
    ev.preventDefault = ev.preventDefault || (() => {});
    ev.stopPropagation = ev.stopPropagation || (() => {});
    for (const fn of this._listeners[type] || []) fn(ev);
    const inline = this['on' + type];
    if (typeof inline === 'function') inline(ev);
  }
  descendants(out) {
    out = out || [];
    for (const c of this.children) { out.push(c); c.descendants(out); }
    return out;
  }
  matches(sel) {
    if (sel.startsWith('.')) return sel.slice(1).split('.').every((c) => this._classes.has(c));
    if (sel.startsWith('#')) return this.id === sel.slice(1);
    return this.tagName === sel.toUpperCase();
  }
  querySelector(sel) { return this.descendants().find((e) => e.matches(sel)) || null; }
  querySelectorAll(sel) {
    const list = this.descendants().filter((e) => e.matches(sel));
    list.forEach = Array.prototype.forEach.bind(list);
    return list;
  }
  closest(sel) {
    let e = this;
    while (e) { if (e.matches(sel)) return e; e = e.parentElement; }
    return null;
  }
  setAttribute(name, v) { this.attributes[name] = v; if (name === 'class') this.className = v; }
  getAttribute(name) { return this.attributes[name]; }
  focus() {}
  getContext() { return makeCtx2d(); }
}

// --- tiny HTML parser: tags, attributes, nesting. Text is ignored. ---------
function parseHtml(src, registry) {
  const rootEl = new El('body');
  const stack = [rootEl];
  const tagRe = /<\/?([a-zA-Z][\w-]*)((?:\s+[a-zA-Z-][\w-]*(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s">]+))?)*)\s*(\/?)>/g;
  const VOID = new Set(['br', 'hr', 'img', 'input', 'meta', 'link', 'source']);
  let m;
  while ((m = tagRe.exec(src)) !== null) {
    const closing = m[0][1] === '/';
    const tag = m[1].toLowerCase();
    if (tag === 'script' || tag === 'style' || tag === 'title' || tag === 'head' || tag === 'html') {
      if (!closing && (tag === 'script' || tag === 'style')) {
        const close = src.indexOf(`</${tag}>`, tagRe.lastIndex);
        if (close >= 0) tagRe.lastIndex = close;
      }
      continue;
    }
    if (closing) {
      if (stack.length > 1) stack.pop();
      continue;
    }
    const el = new El(tag);
    const attrRe = /([a-zA-Z-][\w-]*)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s">]+)))?/g;
    let a;
    while ((a = attrRe.exec(m[2])) !== null) {
      const name = a[1].toLowerCase();
      const val = a[2] !== undefined ? a[2] : a[3] !== undefined ? a[3] : a[4] !== undefined ? a[4] : '';
      el.attributes[name] = val;
      if (name === 'id') { el.id = val; registry[val] = el; }
      else if (name === 'class') el.className = val;
      else if (name.startsWith('data-')) el.dataset[name.slice(5).replace(/-(\w)/g, (s, c) => c.toUpperCase())] = val;
      else if (name === 'hidden') el.hidden = true;
      else if (name === 'value') el.value = val;
    }
    stack[stack.length - 1].appendChild(el);
    if (!VOID.has(tag) && !m[3]) stack.push(el);
  }
  return rootEl;
}

// --- canvas 2d stub -------------------------------------------------------
function makeCtx2d() {
  const noop = () => {};
  return {
    fillStyle: '', strokeStyle: '', lineWidth: 1, font: '', textAlign: '',
    globalAlpha: 1, imageSmoothingEnabled: true,
    fillRect: noop, clearRect: noop, strokeRect: noop,
    beginPath: noop, moveTo: noop, lineTo: noop, closePath: noop,
    quadraticCurveTo: noop, bezierCurveTo: noop, arcTo: noop,
    fill: noop, stroke: noop, arc: noop, ellipse: noop, rect: noop,
    setTransform: noop, resetTransform: noop, transform: noop,
    createLinearGradient: () => ({ addColorStop: noop }),
    createRadialGradient: () => ({ addColorStop: noop }),
    createPattern: () => null,
    save: noop, restore: noop, clip: noop, translate: noop, scale: noop, rotate: noop,
    fillText: noop, strokeText: noop, setLineDash: noop, drawImage: noop, putImageData: noop,
    measureText: () => ({ width: 10 }),
    createImageData: (w, h) => ({ width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }),
    getImageData: (x, y, w, h) => ({ width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }),
  };
}

// ---------------------------------------------------------------------------
function run() {
  const registry = {};
  const body = parseHtml(html, registry);

  const rafQueue = [];
  let now = 0;

  const documentStub = {
    body,
    getElementById: (id) => registry[id] || null,
    createElement: (tag) => new El(tag),
    createElementNS: (ns, tag) => new El(tag),
    querySelector: (s) => body.querySelector(s),
    querySelectorAll: (s) => body.querySelectorAll(s),
    addEventListener: (t, fn) => { (documentStub._l[t] = documentStub._l[t] || []).push(fn); },
    _l: {},
    hidden: false,
    visibilityState: 'visible',
  };

  const windowStub = {
    innerWidth: 1200, innerHeight: 700,
    addEventListener: (t, fn) => { (windowStub._l[t] = windowStub._l[t] || []).push(fn); },
    removeEventListener: noop2,
    _l: {},
    location: { protocol: 'http:', host: '127.0.0.1:8099' },
    devicePixelRatio: 1,
    setTimeout, clearTimeout, setInterval, clearInterval,
  };
  function noop2() {}

  const sandbox = {
    window: windowStub,
    document: documentStub,
    console,
    Math, Date, JSON, Map, Set, Promise, Array, Object, String, Number, Boolean,
    Uint8Array, Uint8ClampedArray, Int32Array, Float64Array, Error, isNaN, parseInt, parseFloat,
    performance: { now: () => now },
    requestAnimationFrame: (fn) => { rafQueue.push(fn); return rafQueue.length; },
    cancelAnimationFrame: noop2,
    setTimeout, clearTimeout, setInterval, clearInterval,
    // a real (in-memory) store, so the savegame code path is actually exercised
    localStorage: (() => {
      const m = new Map();
      return {
        getItem: (k) => (m.has(k) ? m.get(k) : null),
        setItem: (k, v) => m.set(k, String(v)),
        removeItem: (k) => m.delete(k),
      };
    })(),
    // enough of fetch/Image for the sprite loader to run its real code path
    fetch: (url) => {
      const p2 = path.join(root, 'public', String(url).replace(/^\/+/, ''));
      if (!fs.existsSync(p2)) return Promise.resolve({ ok: false });
      return Promise.resolve({ ok: true, json: () => Promise.resolve(JSON.parse(fs.readFileSync(p2, 'utf8'))) });
    },
    Image: class {
      set src(v) {
        this._src = v;
        const p2 = path.join(root, 'public', String(v).replace(/^\/+/, ''));
        const ok = fs.existsSync(p2);
        setTimeout(() => { if (ok && this.onload) this.onload(); else if (this.onerror) this.onerror(); }, 0);
      }
      get src() { return this._src; }
    },
    Path2D: class { moveTo() {} lineTo() {} closePath() {} arc() {} },
    WebSocket: class { constructor() { this.readyState = 0; } send() {} close() {} },
    location: windowStub.location,
  };
  sandbox.window.document = documentStub;
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);

  // ---- extract and run every inlined script, in document order ----
  // build.js puts the WebP asset map in its own block ahead of the bundle, so
  // taking only the first match loaded the map and never the game.
  const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((h) => h[1]);
  if (!blocks.length) throw new Error('kein <script>-Block in public/index.html gefunden');
  const errors = [];
  let total = 0;
  for (let i = 0; i < blocks.length; i++) {
    try {
      vm.runInContext(blocks[i], sandbox, { filename: 'bundle' + i + '.js' });
    } catch (e) {
      console.log('FEHLGESCHLAGEN: Bundle wirft beim Laden: ' + e.stack);
      process.exit(1);
    }
    total += blocks[i].length;
  }
  console.log('  Bundle geladen (' + blocks.length + ' Blöcke, '
              + (total / 1024).toFixed(0) + ' KB)');

  // ---- fire DOMContentLoaded -> boot() ----
  try {
    for (const fn of windowStub._l['DOMContentLoaded'] || []) fn({});
  } catch (e) {
    console.log('FEHLGESCHLAGEN: boot() wirft: ' + e.stack);
    process.exit(1);
  }
  console.log('  boot() durchgelaufen, ' + rafQueue.length + ' Frame angefordert');

  const pump = (frames, dtMs) => {
    for (let i = 0; i < frames; i++) {
      const fn = rafQueue.shift();
      if (!fn) break;
      now += dtMs;
      try { fn(now); } catch (e) { errors.push(e); if (errors.length > 3) return; }
    }
  };

  // ---- a few frames on the menu screen ----
  pump(5, 16);
  if (errors.length) {
    console.log('FEHLGESCHLAGEN: Ausnahme im Menü-Frame: ' + errors[0].stack);
    process.exit(1);
  }

  // ---- start a singleplayer match through the real button ----
  const startBtn = registry['startBtn'];
  if (!startBtn) { console.log('FEHLGESCHLAGEN: startBtn nicht im DOM'); process.exit(1); }
  try {
    startBtn.dispatch('click', {});
  } catch (e) {
    console.log('FEHLGESCHLAGEN: Spielstart wirft: ' + e.stack);
    process.exit(1);
  }

  // top-level `const` in a vm script lives in the global lexical scope, not on
  // the context object, so state has to be read by evaluating an expression
  const evalIn = (expr) => vm.runInContext(expr, sandbox);
  const G = evalIn('typeof G !== "undefined" ? G : null');
  if (!G || !G.running) { console.log('FEHLGESCHLAGEN: Spiel läuft nach dem Start nicht'); process.exit(1); }
  console.log(`  Partie gestartet: ${G.players.length} Spieler, ${G.units.length} Einheiten, Karte ${G.world.w}x${G.world.h}`);

  // ---- run ~30 seconds of game time at 60 fps ----
  const startRes = Object.assign({}, G.players[0].res);
  pump(1800, 16.7);
  if (errors.length) {
    console.log('FEHLGESCHLAGEN: Ausnahme in der Spielschleife: ' + errors[0].stack);
    process.exit(1);
  }

  // ---- issue a real command through the command layer ----
  const vill = G.units.find((u) => u.owner === 0 && u.type === 'villager');
  G.selection.clear();
  G.selection.add('u' + vill.id);
  evalIn(`submitCommand({ c: CMD.MOVE, u: [${vill.id}], x: 40, y: 40 });`);
  const before = { x: vill.x, y: vill.y };
  pump(600, 16.7);

  const moved = Math.hypot(vill.x - before.x, vill.y - before.y);
  const g0 = G.players[0].stats.gathered;
  const gathered = Object.keys(g0).reduce((s, r) => s + (g0[r] || 0), 0);
  const prod0 = G.players[0].stats.produced || {};
  const produced = Object.keys(prod0).reduce((s, r) => s + (prod0[r] || 0), 0);

  console.log(`  ${G.tick} Ticks simuliert (${G.time.toFixed(1)}s Spielzeit)`);
  console.log(`  gesammelt: ${gathered.toFixed(0)} · produziert: ${produced.toFixed(0)}`
    + ` · Einwohner ${Math.floor(G.players[0].residents)} · Einheiten ${G.players[0].pop}/${G.players[0].popCap}`);
  console.log(`  Befehl ausgeführt: Dorfbewohner ${vill.id} ist ${moved.toFixed(1)} Felder gelaufen`);

  // ---- savegame: does a save/load roundtrip continue the same match? ----
  // The real check is not that loading restores the hash, but that the loaded
  // match keeps simulating into the *same future* as the one it came from.
  // Anything a save forgets shows up as a divergence within a few seconds.
  const sv = evalIn(`(function () {
    const STEPS = 400;
    const h0 = stateHash();
    const blob = JSON.stringify(serializeGame('test'));
    for (let i = 0; i < STEPS; i++) simTick(TICK_DT);
    const h1 = stateHash();
    applySave(JSON.parse(blob));
    const h0b = stateHash();
    for (let i = 0; i < STEPS; i++) simTick(TICK_DT);
    const h1b = stateHash();
    writeSave('1', 'test');
    const stored = readSave('1');
    return { h0, h0b, h1, h1b, bytes: blob.length, stored: !!(stored && stored.v === 1), units: G.units.length };
  })()`);

  console.log(`  Spielstand: ${(sv.bytes / 1024).toFixed(0)} KB, Zustand nach dem Laden `
    + `${sv.h0 === sv.h0b ? 'identisch' : 'ABWEICHEND'}, 400 Ticks später `
    + `${sv.h1 === sv.h1b ? 'identisch' : 'ABWEICHEND'}`);
  if (errors.length) {
    console.log('FEHLGESCHLAGEN: Ausnahme beim Speichern/Laden: ' + errors[0].stack);
    process.exit(1);
  }

  const problems = [];
  if (sv.h0 !== sv.h0b) problems.push('geladener Spielstand weicht sofort ab');
  if (sv.h1 !== sv.h1b) problems.push('geladener Spielstand läuft anders weiter');
  if (!sv.stored) problems.push('Spielstand nicht in localStorage geschrieben');
  if (G.tick < 500) problems.push(`zu wenige Ticks (${G.tick})`);
  if (gathered <= 0) problems.push('nichts gesammelt');
  if (moved < 1) problems.push('Bewegungsbefehl blieb wirkungslos');
  if (errors.length) problems.push(errors.length + ' Ausnahmen');

  console.log('');
  if (problems.length) { console.log('FEHLGESCHLAGEN: ' + problems.join(', ')); process.exit(1); }
  console.log('BESTANDEN: Client bootet, startet eine Partie, simuliert, rendert, führt Befehle aus'
    + ' und überlebt Speichern und Laden.');
}

run();
