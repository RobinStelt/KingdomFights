// ---------------------------------------------------------------------------
// render_sprites.js - sprite atlas loading, plus figuring out which cell of
// which sheet a building, villager, soldier or beast is on right now.
//
// Buildings are modelled in Blender and rendered to isometric PNGs by
// tools/blender_buildings.py; villagers, soldiers and beasts likewise by
// tools/blender_villager.py & friends. The canvas code elsewhere falls back
// to procedural shapes whenever a sprite is missing, so the game still runs
// from a clean checkout before anything has been rendered.
// ---------------------------------------------------------------------------
'use strict';

const Sprites = { manifest: null, base: 'assets/buildings/', img: {},
                  ready: false, failed: {} };

function loadBuildingSprites(base) {
  base = base || 'assets/buildings/';
  // opening the file straight off disk has no fetch and no server; the
  // procedural renderer covers that case rather than throwing
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      // Only the manifest is fetched. Two hundred building images and their
      // animation frames come to a hundred and forty megabytes of decoded
      // bitmap, and pulling all of it in before the first frame is what left a
      // player looking at an empty map. Each is fetched when first drawn.
      Sprites.manifest = m;
      Sprites.base = base;
      Sprites.ready = true;
    })
    .catch(() => { Sprites.ready = false; });
}

// assets/buildings/<key>/body, and <key>/<layer>_NN beside it.
function buildingImage(key, name) {
  const path = key + '/' + (name || 'body');
  let img = Sprites.img[path];
  if (img === undefined) {
    if (typeof Image !== 'function') return null;
    img = new Image();
    img.src = assetUrl(Sprites.base, path);
    Sprites.img[path] = img;
  }
  return img;
}

// ---------------------------------------------------------------------------
// Villager sprite sheets. tools/blender_villager.py models the figure at human
// size, animates it and renders the whole cycle as one grid: columns are the
// frames of a stroke, rows are the facings -- two for work at a fixed spot, a
// side view and its mirror, eight for walking, which crosses open ground in
// every direction and read as a skid at two. A second sheet marks the parts
// that carry the player colour, so the same figure serves every player.
// ---------------------------------------------------------------------------
const UnitSprites = { manifest: null, base: 'assets/units/', img: {},
                      tint: {}, outline: {} };

// Lazily fetched, once, and remembered even while still decoding.
function sheetImage(name) {
  let img = UnitSprites.img[name];
  if (img === undefined) {
    if (typeof Image !== 'function') return null;
    img = new Image();
    img.src = assetUrl(UnitSprites.base, name);
    UnitSprites.img[name] = img;
  }
  return img;
}

function loadUnitSprites(base) {
  base = base || 'assets/units/';
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      UnitSprites.manifest = m;
      // Nothing is fetched here. There are close to three hundred sheets, and
      // eagerly decoding all of them cost a quarter of a gigabyte of bitmaps
      // before the first frame -- enough to wedge the tab. A sheet is loaded
      // the first time something actually needs it; until then the caller
      // falls back, which it already knew how to do.
      UnitSprites.base = base;
    })
    .catch(() => {});
}

// ---------------------------------------------------------------------------
// Wild und Vieh. tools/blender_beasts.py schreibt sie nach assets/beasts/ mit
// eigenem Manifest: ein Schaf ist keine Einheit, es hat keine Teamfarbe und
// keinen Besitzer, und es gehoert so wenig in den Einheitenordner wie ein Baum.
// Die Reittiere bleiben drueben bei den Einheiten -- die traegt ein Reiter.
// ---------------------------------------------------------------------------
const BeastSprites = { manifest: null, base: 'assets/beasts/', img: {} };

function beastSheetImage(name) {
  let img = BeastSprites.img[name];
  if (img === undefined) {
    if (typeof Image !== 'function') return null;
    img = new Image();
    img.src = assetUrl(BeastSprites.base, name);
    BeastSprites.img[name] = img;
  }
  return img;
}

function loadBeastSprites(base) {
  base = base || 'assets/beasts/';
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      BeastSprites.manifest = m;
      BeastSprites.base = base;
    })
    .catch(() => {});
}

// ---------------------------------------------------------------------------
// Trees. tools/blender_props.py writes species that have had their tree-pass
// to assets/trees/ with their own manifest (Section 3b) -- they are not
// units and do not belong mixed into that sheet folder. Species that have
// not been through the pass yet still render into assets/units/ and are
// found there by propCell's UnitSprites fallback below, so an in-progress
// pass never breaks the species it has not reached yet.
// ---------------------------------------------------------------------------
const TreeSprites = { manifest: null, base: 'assets/trees/', img: {} };

function treeSheetImage(name) {
  let img = TreeSprites.img[name];
  if (img === undefined) {
    if (typeof Image !== 'function') return null;
    img = new Image();
    img.src = assetUrl(TreeSprites.base, name);
    TreeSprites.img[name] = img;
  }
  return img;
}

function loadTreeSprites(base) {
  base = base || 'assets/trees/';
  if (typeof fetch !== 'function' || typeof Image !== 'function') return;
  fetch(base + 'manifest.json')
    .then((r) => (r.ok ? r.json() : Promise.reject(new Error('kein Manifest'))))
    .then((m) => {
      TreeSprites.manifest = m;
      TreeSprites.base = base;
    })
    .catch(() => {});      // a clean checkout has no assets/trees/ yet
}

// The colour mask filled with one player's colour, built once per colour. The
// alternative -- tinting every frame as it is drawn -- costs an offscreen pass
// per villager per frame, which is exactly the wrong place to spend it.
function teamTint(key, color) {
  const per = UnitSprites.tint[key] || (UnitSprites.tint[key] = {});
  if (key + color in per) return per[key + color];
  // Not until the source has actually decoded. Building from an Image that is
  // still in flight gives a 0x0 canvas, which drawImage refuses -- and since
  // the result was cached, that sheet stayed broken for the whole session.
  const src = sheetImage(key + '_team');
  if (!src || !src.complete || !src.naturalWidth) return null;
  let out = null;
  try {
    if (typeof document !== 'undefined') {
      const c = document.createElement('canvas');
      c.width = src.width; c.height = src.height;
      const g = c.getContext('2d');
      g.drawImage(src, 0, 0);
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = color;
      g.fillRect(0, 0, c.width, c.height);
      out = c;
    }
  } catch (e) { out = null; }               // no canvas in the headless tests
  per[key + color] = out;
  return out;
}

// Returns false when there is no sheet for this action, and the vector
// villager below takes over -- a fresh checkout has no renders yet.
function villagerMove(u, resting) {
  if (u.act) return u.act;                  // chop, mine, farm, forage, hunt, build
  if (u.path) return 'walk';
  return resting ? 'idle' : 'stand';
}

// Which cell of which sheet this villager is on, and where it goes on screen.
// Both the normal draw and the occlusion outline need exactly this, and they
// have to agree to the pixel or the outline slips off the figure.
// A soldier's sheet is chosen by his own type, not by the player's age: a
// militiaman exists from the Iron Age and a crossbowman from the Age of
// Chivalry, so each is already dressed for his own period.
//
// The attack phase comes out of `u.cooldown`, which the simulation already
// keeps: it is reset to the unit's rate on every blow and counts down to the
// next, so the stroke lands exactly when the damage does. No new state, and
// nothing that could drift between two clients.
function soldierCell(u, p, s, dx) {
  const m = UnitSprites.manifest;
  // a rider and his horse are one sheet: posing them apart on the canvas is
  // what made the old cavalry look like a man hovering over a pony
  const set = m && (u.def.cavalry ? m.cavalry
    : (u.def.ship || u.def.siege) ? m.machine : m.soldier);
  const per = set && set[u.type];
  if (!per) return null;
  const fighting = !u.path && u.order && /attack|flee/.test(u.order.type);
  let move = fighting ? 'attack' : (u.path ? 'walk' : 'stand');
  // a fishing boat has no attack sheet and a transport no reason to; anything
  // missing falls back rather than dropping the unit to its vector stand-in
  if (!per[move]) move = per.stand ? 'stand' : 'walk';
  const info = per[move];
  const base = info && sheetImage(info.sheet);
  if (!base || !base.complete || !base.naturalWidth) return null;
  let raw;
  if (move === 'attack') raw = 1 - (u.cooldown || 0) / Math.max(0.05, u.def.rate);
  else if (move === 'walk') raw = u.anim / (Math.PI * 2);
  else raw = G.time / info.period + u.id * 0.137;
  return cellOf(info, base, raw, p, s, facingRow(u, info));
}

// Which row of the sheet this unit faces. Two-row sheets are a side view and
// its mirror; four- and eight-row sheets are real world directions, which is
// what a horse needs -- seen head-on it is nothing like a flipped side view.
//
// Both are the same sum: the rows run anticlockwise from +x in equal steps, so
// the row is the facing rounded to the nearest step. Eight rows is the cavalry
// and the walking villager, where a quadrant of error made the figure walk
// sideways to its own body.
// Dieselbe Rechnung wie facingRow, nur fuer Tiere: die haben eine Richtung
// erst, seit sie sichtbar zum Nachbarfeld ziehen. Vorher -- und bei allem, was
// nie gezogen ist -- streut die id die Herde ueber die Reihen.
function beastRow(n, info) {
  const rows = Math.max(1, info.rows);
  if (n.facing === undefined) return n.id % rows;
  return facingRow(n, info);
}

function facingRow(u, info) {
  const n = info.facings && info.facings.length;
  if (n === 4 || n === 8) {
    const q = Math.round(u.facing / (2 * Math.PI / n));
    return ((q % n) + n) % n;             // 0 = +x, then +y, -x, -y in turn
  }
  return Math.cos(u.facing) >= 0 ? 0 : 1;
}

function cellOf(info, base, raw, p, s, row) {
  const cyc = ((raw % 1) + 1) % 1;
  const col = Math.min(info.cols - 1, Math.floor(cyc * info.cols));
  const q = info.ss || 1;                 // the sheet is stored supersampled
  return {
    key: info.sheet, img: base,
    sx: col * info.cw * q, sy: Math.min(info.rows - 1, row) * info.ch * q,
    sw: info.cw * q, sh: info.ch * q,
    x: p.x - info.ax * s, y: p.y - info.ay * s,
    w: info.cw * s, h: info.ch * s,
  };
}

// Sheep, boar and deer. They are resource nodes, not units: the graze loop
// runs off the wall clock with the node's own offset, or a whole herd would
// chew in lockstep. Ein Tier, das noch nie gezogen ist, hat keine Richtung --
// dann entscheidet die id, damit eine Herde nicht in Reih und Glied steht.
function beastCell(n, p, z, kind) {
  const set = BeastSprites.manifest && BeastSprites.manifest.beast;
  const per = set && set[kind];
  // Once anything has been taken off it, it has been hunted. `amount` is
  // simulation state the client already has, so no new flag is needed.
  const full = RESOURCE_NODES[n.type] && RESOURCE_NODES[n.type].amount;
  const hunted = full && n.amount < full - 0.01;
  // Ein Tier, das gerade seinen Platz wechselt, laeuft oder springt, statt
  // weiter Gras zu ruppen -- der Hase im Satz, alle anderen im Schritt.
  const moving = !hunted && G.time < (n.moveUntil || 0);
  const gaitInfo = moving && per && (per.hop || per.walk);
  const info = per && ((hunted && per.dead) || gaitInfo || per.graze);
  const base = info && beastSheetImage(info.sheet);
  if (!base || !base.complete || !base.naturalWidth) return null;
  // Der Gang ist auf den Moment des Losgehens gephast, nicht auf die
  // gemeinsame Uhr, sonst faengt der Satz mittendrin an.
  const raw = gaitInfo
    ? (G.time - n.moveStart) / info.period
    : G.time / info.period + n.id * 0.173;
  return cellOf(info, base, raw, p, z, beastRow(n, info));
}

function villagerCell(u, p, s, dx, resting) {
  const byAge = UnitSprites.manifest && UnitSprites.manifest.villager;
  if (!byAge) return null;
  // The villager wears the age his owner has reached. A player who is not
  // there yet falls back to the newest wardrobe that exists.
  let set = null;
  for (let a = (G.players[u.owner].age | 0); a >= 0 && !set; a--) set = byAge[a];
  const move = villagerMove(u, resting);
  // No dedicated sheet for workshop labour yet -- the hammering "build" swing
  // reads as generic work until real per-job art exists (see todo_worker_ai.md).
  const info = (set && set[move]) || (move === 'work' && set && set.build);
  const key = info && info.sheet;
  const base = key && sheetImage(key);
  if (!base || !base.complete || !base.naturalWidth) return null;
  // u.anim advances only while the villager works or walks, so a stroke stops
  // the moment he does -- one swing is a full turn of that phase. Standing and
  // sitting leave it untouched, so those two breathe off the wall clock.
  const raw = info.clock === 'time'
    ? G.time / info.period + u.id * 0.137
    : u.anim / (Math.PI * 2);
  return cellOf(info, base, raw, p, s, facingRow(u, info));
}

function unitCell(u, p, s, dx, resting) {
  return u.type === 'villager'
    ? villagerCell(u, p, s, dx, resting)
    : soldierCell(u, p, s, dx);
}

function drawVillagerSprite(ctx, u, p, s, color, dx, resting) {
  const c = unitCell(u, p, s, dx, resting);
  if (!c) return false;
  ctx.drawImage(c.img, c.sx, c.sy, c.sw, c.sh, c.x, c.y, c.w, c.h);
  const tint = teamTint(c.key, color);
  if (tint) ctx.drawImage(tint, c.sx, c.sy, c.sw, c.sh, c.x, c.y, c.w, c.h);
  return true;
}

// An outline of the figure's own shape, in the player's colour: the sheet
// dilated by a pixel or two with the figure itself punched back out. Built
// once per sheet and colour, because doing it per frame would mean an
// offscreen pass per villager.
function outlineSheet(key, color) {
  const per = UnitSprites.outline[key] || (UnitSprites.outline[key] = {});
  if (color in per) return per[color];
  const src = sheetImage(key);
  if (!src || !src.complete || !src.naturalWidth) return null;   // see teamTint
  let out = null;
  try {
    if (typeof document !== 'undefined') {
      const w = src.width, h = src.height;
      const sil = document.createElement('canvas');
      sil.width = w; sil.height = h;
      const sg = sil.getContext('2d');
      sg.drawImage(src, 0, 0);
      sg.globalCompositeOperation = 'source-in';
      sg.fillStyle = color;
      sg.fillRect(0, 0, w, h);

      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      const g = c.getContext('2d');
      // Eight offsets, not a filled disc: a disc of radius four is fifty-odd
      // blits of a whole sheet, and on a cavalry sheet that is a hundred
      // megapixels of work for a one-pixel line nobody can tell apart.
      const r = 3;
      for (const [ox, oy] of [[-r, 0], [r, 0], [0, -r], [0, r],
                              [-r, -r], [r, -r], [-r, r], [r, r]]) {
        g.drawImage(sil, ox, oy);
      }
      g.globalCompositeOperation = 'destination-out';
      g.drawImage(src, 0, 0);             // leave only the ring around it
      out = c;
    }
  } catch (e) { out = null; }             // no canvas in the headless tests
  per[color] = out;
  return out;
}

// A frame from an animated layer, or null while it is still loading. Each
// building gets its own phase offset so a row of mills does not turn in step.
// `key` overrides which sheet the frame comes from -- a building under
// construction runs the layers of its construction site, not its own.
function animFrame(b, layer, key) {
  const phase = (G.time / layer.period + (b.id % 7) / 7) % 1;
  const i = Math.floor(phase * layer.frames) % layer.frames;
  const img = buildingImage(key || b.type, layer.name + '_' + String(i).padStart(2, '0'));
  return img && img.complete && img.naturalWidth ? img : null;
}
