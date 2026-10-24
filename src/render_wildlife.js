// ---------------------------------------------------------------------------
// render_wildlife.js - trees, mineral deposits, berries and grazing animals.
// The procedural fallbacks used whenever a rendered prop/beast sheet has not
// loaded (or does not exist) yet.
// ---------------------------------------------------------------------------
'use strict';

function drawTree(ctx, n, p, z) {
  const s = z;
  ctx.fillStyle = 'rgba(0,0,0,0.22)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 2 * s, 13 * s, 6 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#5a4127';
  ctx.fillRect(p.x - 2 * s, p.y - 12 * s, 4 * s, 14 * s);
  const shade = (n.x * 7 + n.y * 13) % 3;
  ctx.fillStyle = ['#2f5d2a', '#356a2e', '#284f24'][shade];
  ctx.beginPath();
  ctx.moveTo(p.x, p.y - 40 * s);
  ctx.lineTo(p.x + 13 * s, p.y - 12 * s);
  ctx.lineTo(p.x - 13 * s, p.y - 12 * s);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = ['#3a7034', '#417d39', '#31612c'][shade];
  ctx.beginPath();
  ctx.moveTo(p.x, p.y - 50 * s);
  ctx.lineTo(p.x + 10 * s, p.y - 24 * s);
  ctx.lineTo(p.x - 10 * s, p.y - 24 * s);
  ctx.closePath();
  ctx.fill();
}

// ---------------------------------------------------------------------------
// Mineral deposits. Each one gets its own rock shape and mineral colour, so a
// clay pit never looks like a coal seam -- and certainly never like a sheep.
// ---------------------------------------------------------------------------
const DEPOSIT_STYLE = {
  stone:     { rock: ['#a8a8b4', '#8b8b98'], vein: '#d5d5de', grains: '#c4c4cf', form: 'boulder' },
  clay:      { rock: ['#a0603f', '#824c31'], vein: '#c07a52', grains: '#b06a4a', form: 'mound' },
  sand:      { rock: ['#d8c48a', '#bfa96f'], vein: '#efe0b0', grains: '#e8d4a0', form: 'mound' },
  coal:      { rock: ['#3f3c3a', '#2b2927'], vein: '#6a6560', grains: '#141312', form: 'boulder' },
  ironore:   { rock: ['#8b6f5e', '#6d5647'], vein: '#b5714a', grains: '#a35f3c', form: 'boulder' },
  copperore: { rock: ['#8a6b52', '#6d543f'], vein: '#4fae94', grains: '#63c4a8', form: 'boulder' },
  goldore:   { rock: ['#8a7a4a', '#6d5f38'], vein: '#f2cf4a', grains: '#ffe07a', form: 'boulder' },
};

function drawDeposit(ctx, n, p, z) {
  const st = DEPOSIT_STYLE[n.type];
  const s = z;
  // a stable per-node wobble so a cluster does not look stamped
  const seed = (n.x * 7 + n.y * 13) % 5;
  const w = 1 + (seed - 2) * 0.06;

  ctx.fillStyle = 'rgba(0,0,0,0.25)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 2 * s, 14 * s * w, 6.5 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  if (st.form === 'mound') {
    // a worked pit: heaped material with a scooped-out face
    ctx.fillStyle = st.rock[1];
    ctx.beginPath();
    ctx.ellipse(p.x, p.y - 2 * s, 14 * s * w, 7 * s, 0, Math.PI, 0);
    ctx.fill();
    ctx.fillStyle = st.rock[0];
    ctx.beginPath();
    ctx.moveTo(p.x - 13 * s * w, p.y - 2 * s);
    ctx.quadraticCurveTo(p.x - 4 * s, p.y - 15 * s, p.x + 6 * s, p.y - 9 * s);
    ctx.quadraticCurveTo(p.x + 12 * s, p.y - 6 * s, p.x + 13 * s * w, p.y - 2 * s);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = st.vein;
    ctx.beginPath();
    ctx.ellipse(p.x + 2 * s, p.y - 4 * s, 6 * s, 2.4 * s, -0.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = st.grains;
    for (let i = 0; i < 5; i++) {
      ctx.beginPath();
      ctx.arc(p.x - 8 * s + i * 4 * s, p.y - 3 * s - (i % 2) * 3 * s, 1.3 * s, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    // an outcrop: two overlapping boulders with a visible seam
    ctx.fillStyle = st.rock[1];
    ctx.beginPath();
    ctx.moveTo(p.x - 14 * s * w, p.y);
    ctx.lineTo(p.x - 9 * s, p.y - 13 * s);
    ctx.lineTo(p.x - 1 * s, p.y - 16 * s);
    ctx.lineTo(p.x + 5 * s, p.y - 10 * s);
    ctx.lineTo(p.x + 12 * s * w, p.y - 2 * s);
    ctx.lineTo(p.x + 3 * s, p.y + 4 * s);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = st.rock[0];
    ctx.beginPath();
    ctx.moveTo(p.x - 9 * s, p.y - 13 * s);
    ctx.lineTo(p.x - 1 * s, p.y - 16 * s);
    ctx.lineTo(p.x + 5 * s, p.y - 10 * s);
    ctx.lineTo(p.x - 2 * s, p.y - 6 * s);
    ctx.closePath();
    ctx.fill();
    // a second, smaller rock in front
    ctx.fillStyle = st.rock[1];
    ctx.beginPath();
    ctx.moveTo(p.x + 4 * s, p.y + 2 * s);
    ctx.lineTo(p.x + 7 * s, p.y - 7 * s);
    ctx.lineTo(p.x + 13 * s, p.y - 5 * s);
    ctx.lineTo(p.x + 14 * s, p.y + 1 * s);
    ctx.closePath();
    ctx.fill();
    // the mineral itself, which is what tells the types apart
    ctx.fillStyle = st.vein;
    ctx.beginPath();
    ctx.moveTo(p.x - 7 * s, p.y - 8 * s);
    ctx.lineTo(p.x - 2 * s, p.y - 12 * s);
    ctx.lineTo(p.x + 1 * s, p.y - 8 * s);
    ctx.lineTo(p.x - 4 * s, p.y - 5 * s);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = st.grains;
    ctx.beginPath();
    ctx.arc(p.x - 4 * s, p.y - 9 * s, 1.8 * s, 0, Math.PI * 2);
    ctx.arc(p.x + 2 * s, p.y - 11 * s, 1.3 * s, 0, Math.PI * 2);
    ctx.arc(p.x + 9 * s, p.y - 3 * s, 1.2 * s, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawBerry(ctx, p, z) {
  const s = z;
  ctx.fillStyle = '#2f5d2a';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y - 6 * s, 12 * s, 9 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#d3435c';
  for (let i = 0; i < 5; i++) {
    const a = i * 1.3;
    ctx.beginPath();
    ctx.arc(p.x + Math.cos(a) * 6 * s, p.y - 6 * s + Math.sin(a) * 4 * s, 2 * s, 0, Math.PI * 2);
    ctx.fill();
  }
}

// ---------------------------------------------------------------------------
// Wildlife. Four legs, a real head and species-specific markings -- fleece and
// a stubby tail on sheep, tusks and bristles on boar, antlers and a dappled
// back on deer. They graze on the spot so the map is never quite still.
// ---------------------------------------------------------------------------
const ANIMAL_STYLE = {
  sheep: { body: '#eee8db', shade: '#d3cbba', head: '#4a4238', leg: '#4a4238',
           bw: 10, bh: 6.4, hx: 9, hy: -11, hr: 3.2 },
  boar:  { body: '#54443a', shade: '#3b2f28', head: '#3b2f28', leg: '#2b231e',
           bw: 11, bh: 6.8, hx: 10, hy: -9, hr: 3.6 },
  deer:  { body: '#a4703c', shade: '#8a5c2f', head: '#a4703c', leg: '#6b4a28',
           bw: 9.5, bh: 5.4, hx: 9, hy: -13, hr: 2.9 },
  // The hare is half the size of the rest and sits low, so the ears are the
  // only part of it that reads at tile size -- they get their own branch below.
  hare:  { body: '#9a7c56', shade: '#7a6142', head: '#9a7c56', leg: '#5f4a33',
           bw: 5.4, bh: 3.6, hx: 5, hy: -6.5, hr: 2.0 },
};

// Trees, bushes and ore. The columns of these sheets are variants, not
// frames: the variant comes from the node id so a tree keeps its shape, and
// the mirrored row doubles the number of looks for nothing.
//
// `col` overrides the variant column. Left out, the column is the id hash
// below and the sheet is a set of interchangeable looks, which is what every
// species wants. The felled tree is the exception: its columns are ordered
// stages of being chopped, so its caller works the column out from how much
// wood the node has left and hands it in. Kept as a parameter rather than a
// special case on the kind name in here, so nothing else has to change and a
// second stage sheet later needs no edit at all.
function propCell(n, p, z, kind, col) {
  // Species that have had their tree-pass live in assets/trees/ with their
  // own manifest; everything else (deposits, berries, and tree species not
  // rewritten yet) is still in assets/units/ -- try the tree sheet first and
  // fall back, so a species mid-migration never goes blank either way.
  const treeSet = TreeSprites.manifest && TreeSprites.manifest.prop;
  const treeInfo = treeSet && treeSet[kind];
  if (treeInfo) {
    const timg = treeSheetImage(treeInfo.sheet);
    if (timg && timg.complete && timg.naturalWidth) {
      const q = treeInfo.ss || 1;
      const c = propColumn(n, treeInfo.cols, col);
      // the mirror row stays keyed off the id alone -- if it followed the
      // column a felled tree would flip left-right as it was chopped
      const row = (n.id >> 3) & 1;
      return {
        key: treeInfo.sheet, img: timg,
        sx: c * treeInfo.cw * q, sy: row * treeInfo.ch * q,
        sw: treeInfo.cw * q, sh: treeInfo.ch * q,
        x: p.x - treeInfo.ax * z, y: p.y - treeInfo.ay * z,
        w: treeInfo.cw * z, h: treeInfo.ch * z,
      };
    }
  }
  const set = UnitSprites.manifest && UnitSprites.manifest.prop;
  const info = set && set[kind];
  const base = info && sheetImage(info.sheet);
  if (!base || !base.complete || !base.naturalWidth) return null;
  const q = info.ss || 1;
  const c = propColumn(n, info.cols, col);
  const row = (n.id >> 3) & 1;
  return {
    key: info.sheet, img: base,
    sx: c * info.cw * q, sy: row * info.ch * q,
    sw: info.cw * q, sh: info.ch * q,
    x: p.x - info.ax * z, y: p.y - info.ay * z,
    w: info.cw * z, h: info.ch * z,
  };
}

function propColumn(n, cols, col) {
  if (col === undefined || col === null || col < 0) return (n.id * 7919) % cols;
  return Math.max(0, Math.min(cols - 1, col | 0));
}

// How many variants a prop sheet has, or 0 while its manifest is still on the
// way. A caller that needs to pick a column by hand has to know this, and a 0
// is its cue to leave the column alone rather than guess one.
function propCols(kind) {
  const t = TreeSprites.manifest && TreeSprites.manifest.prop;
  if (t && t[kind]) return t[kind].cols;
  const u = UnitSprites.manifest && UnitSprites.manifest.prop;
  return u && u[kind] ? u[kind].cols : 0;
}

function drawProp(ctx, n, p, z, kind, col) {
  const c = propCell(n, p, z, kind, col);
  if (!c) return false;
  ctx.drawImage(c.img, c.sx, c.sy, c.sw, c.sh, c.x, c.y, c.w, c.h);
  return true;
}

// Wo ein Tier gerade wirklich steht, in Weltkoordinaten. Feldmitte plus dem
// Versatz, den updateAnimals ihm gegeben hat, und waehrend des Sprungfensters
// von der alten Position herueberblendend -- ohne das Blenden wuerde der Hase
// von Haken zu Haken springen statt zu huepfen.
function animalPos(n) {
  let x = n.x + 0.5 + (n.ox || 0);
  let y = n.y + 0.5 + (n.oy || 0);
  const left = (n.moveUntil || 0) - G.time;
  if (left > 0 && n.fromX !== undefined) {
    // 1 beim Losgehen, 0 am Ziel. Der Hase setzt in einem Bogen ueber, der ihn
    // vorne beschleunigt und hinten absetzen laesst; wer laeuft, legt den Weg
    // gleichmaessig zurueck -- eine Kurve daraufgelegt sieht aus wie huepfen.
    const span = Math.max(0.001, (n.moveUntil - n.moveStart));
    const t = U.clamp(left / span, 0, 1);
    const gait = RESOURCE_NODES[n.type] && RESOURCE_NODES[n.type].gait;
    const k = gait === 'hop' ? Math.sin(t * Math.PI * 0.5) : t;
    x += (n.fromX - x) * k;
    y += (n.fromY - y) * k;
  }
  return { x, y };
}

function drawAnimal(ctx, n, p, z, kind) {
  const cell = beastCell(n, p, z, kind);
  if (cell) {                              // no team colour on livestock
    ctx.drawImage(cell.img, cell.sx, cell.sy, cell.sw, cell.sh,
                  cell.x, cell.y, cell.w, cell.h);
    return;
  }

  const st = ANIMAL_STYLE[kind] || ANIMAL_STYLE.deer;
  const s = z;
  const dir = ((n.x * 3 + n.y) % 2) ? 1 : -1;
  // grazing: the head dips on a slow, per-animal cycle
  const t = G.time * 0.7 + n.id * 1.7;
  const graze = Math.max(0, Math.sin(t)) * 4 * s;
  const step = Math.sin(t * 1.6) * 1.2 * s;

  ctx.fillStyle = 'rgba(0,0,0,0.24)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1.5 * s, st.bw * 1.05 * s, 4 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  const by = p.y - st.bh * s - 1 * s;

  // legs, front pair offset from back so they read as four
  ctx.strokeStyle = st.leg;
  ctx.lineWidth = 1.9 * s;
  ctx.lineCap = 'round';
  const legs = [[-0.62, step], [-0.38, -step], [0.42, -step], [0.66, step]];
  for (const [f, sw] of legs) {
    const lx = p.x + f * st.bw * s * dir;
    ctx.beginPath();
    ctx.moveTo(lx, by + st.bh * 0.5 * s);
    ctx.lineTo(lx + sw, p.y);
    ctx.stroke();
  }
  ctx.lineCap = 'butt';

  // body
  ctx.fillStyle = st.body;
  ctx.beginPath();
  ctx.ellipse(p.x, by, st.bw * s, st.bh * s, 0, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = st.shade;
  ctx.beginPath();
  ctx.ellipse(p.x, by + st.bh * 0.42 * s, st.bw * 0.92 * s, st.bh * 0.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  if (kind === 'sheep') {
    ctx.fillStyle = st.body;
    for (let i = 0; i < 5; i++) {
      const a = -0.4 + i * 0.55;
      ctx.beginPath();
      ctx.arc(p.x + Math.cos(a) * st.bw * 0.66 * s,
              by - st.bh * 0.45 * s + Math.sin(a) * 1.6 * s, 3.4 * s, 0, Math.PI * 2);
      ctx.fill();
    }
  } else if (kind === 'boar') {
    ctx.strokeStyle = '#241d18';
    ctx.lineWidth = 1.3 * s;
    for (let i = 0; i < 5; i++) {
      const bx = p.x - st.bw * 0.5 * s + i * st.bw * 0.25 * s;
      ctx.beginPath();
      ctx.moveTo(bx, by - st.bh * 0.85 * s);
      ctx.lineTo(bx + 1 * s * dir, by - st.bh * 1.5 * s);
      ctx.stroke();
    }
  } else {
    ctx.fillStyle = 'rgba(245,232,205,0.75)';
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.arc(p.x - 4 * s + i * 3.4 * s, by - 1.6 * s - (i % 2) * 2.4 * s, 1.1 * s, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // neck and head
  const hx = p.x + st.hx * s * dir;
  const hy = by + st.hy * s + graze;
  ctx.strokeStyle = st.body;
  ctx.lineWidth = 4 * s;
  ctx.beginPath();
  ctx.moveTo(p.x + st.bw * 0.55 * s * dir, by - st.bh * 0.2 * s);
  ctx.lineTo(hx, hy + 2 * s);
  ctx.stroke();
  ctx.fillStyle = st.head;
  ctx.beginPath();
  ctx.ellipse(hx, hy, st.hr * 1.25 * s, st.hr * s, 0.3 * dir, 0, Math.PI * 2);
  ctx.fill();

  // muzzle
  ctx.fillStyle = kind === 'sheep' ? '#5a5148' : shade(st.head, -18);
  ctx.beginPath();
  ctx.ellipse(hx + st.hr * 0.95 * s * dir, hy + 1 * s, 1.9 * s, 1.5 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // eye
  ctx.fillStyle = '#15100c';
  ctx.beginPath();
  ctx.arc(hx + st.hr * 0.25 * s * dir, hy - 0.8 * s, 0.7 * s, 0, Math.PI * 2);
  ctx.fill();

  if (kind === 'boar') {
    ctx.strokeStyle = '#e8e0cc';
    ctx.lineWidth = 1.5 * s;
    ctx.beginPath();
    ctx.moveTo(hx + st.hr * 0.8 * s * dir, hy + 1.6 * s);
    ctx.lineTo(hx + st.hr * 1.5 * s * dir, hy - 1.6 * s);
    ctx.stroke();
    ctx.fillStyle = st.head;                       // ear
    ctx.beginPath();
    ctx.moveTo(hx - 1 * s * dir, hy - 2.6 * s);
    ctx.lineTo(hx - 3 * s * dir, hy - 6 * s);
    ctx.lineTo(hx + 1 * s * dir, hy - 4 * s);
    ctx.closePath(); ctx.fill();
  } else if (kind === 'deer') {
    ctx.strokeStyle = '#b8935e';
    ctx.lineWidth = 1.5 * s;
    for (const side of [-1, 1]) {
      const ax = hx + side * 1.4 * s;
      ctx.beginPath();
      ctx.moveTo(ax, hy - 2 * s);
      ctx.lineTo(ax + side * 2.4 * s, hy - 8 * s);
      ctx.moveTo(ax + side * 1.2 * s, hy - 5 * s);
      ctx.lineTo(ax + side * 5 * s, hy - 6.5 * s);
      ctx.moveTo(ax + side * 2 * s, hy - 7 * s);
      ctx.lineTo(ax + side * 4.6 * s, hy - 10 * s);
      ctx.stroke();
    }
  } else if (kind === 'hare') {
    ctx.fillStyle = st.head;                       // the long upright ears
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.ellipse(hx - 0.6 * s * dir + side * 1.1 * s, hy - 4.2 * s,
                  1.0 * s, 3.4 * s, side * 0.22, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = '#3a2c1f';                     // dark tips
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.ellipse(hx - 0.6 * s * dir + side * 1.4 * s, hy - 6.9 * s,
                  0.7 * s, 1.1 * s, side * 0.22, 0, Math.PI * 2);
      ctx.fill();
    }
  } else {
    ctx.fillStyle = st.head;                       // sheep ears
    for (const side of [-1, 1]) {
      ctx.beginPath();
      ctx.ellipse(hx - 0.5 * s * dir, hy - 1.5 * s + side * 2.2 * s, 2.1 * s, 1.1 * s,
                  side * 0.5, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // tail
  ctx.strokeStyle = st.shade;
  ctx.lineWidth = kind === 'deer' ? 1.6 * s : 2.4 * s;
  if (kind === 'hare') ctx.strokeStyle = '#e6dccb';   // the pale scut
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(p.x - st.bw * 0.9 * s * dir, by - st.bh * 0.3 * s);
  ctx.lineTo(p.x - st.bw * 1.15 * s * dir, by + (kind === 'deer' ? -3 : 1) * s);
  ctx.stroke();
  ctx.lineCap = 'butt';
}
