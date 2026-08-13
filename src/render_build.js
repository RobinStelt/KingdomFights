// ---------------------------------------------------------------------------
// render_build.js - what each building looks like
//
// 98 buildings can't be told apart by tint alone, and hand-drawing 98 sprites
// is neither practical nor maintainable. So each building is described by a
// base shape plus a handful of props, and both are drawn procedurally:
//
//     brickworks: yard + kiln + chimney + smoke + brick stacks
//     mill:       round tower + turning sails
//     ironmine:   pit head + winding frame + ore cart
//
// The props are the part that carries the meaning: you should be able to point
// at a roof from across the map and say "that's the bakery" because it has an
// oven mouth and a smoking chimney, not because it is a slightly warmer brown.
// ---------------------------------------------------------------------------
'use strict';

// --- materials -------------------------------------------------------------
const MAT = {
  timber:    { wall: ['#a98d5f', '#8a7049'], trim: '#6b5433' },
  darkwood:  { wall: ['#7d6544', '#63503a'], trim: '#4a3c2a' },
  brick:     { wall: ['#a4614a', '#844c3a'], trim: '#6d3d2e' },
  stone:     { wall: ['#b3aa96', '#948c7a'], trim: '#6f6a5c' },
  paleStone: { wall: ['#cfc8b2', '#ada693'], trim: '#8a8371' },
  sooty:     { wall: ['#75706b', '#5b5754'], trim: '#3d3a37' },
  plaster:   { wall: ['#d8cdb4', '#b5ab94'], trim: '#8a7f68' },
  marble:    { wall: ['#e2ded0', '#c2bdac'], trim: '#9a9484' },
};
const ROOF = {
  thatch: '#9a7a3e', tile: '#a8543a', slate: '#5d6470', shingle: '#8a6238',
  lead: '#7b8590', copper: '#4f8a76', none: null,
};

// look(shape, material, roof, height, props)
function L(shape, mat, roof, h, props) {
  return { shape, mat, roof, h, props: props || [] };
}

// ---------------------------------------------------------------------------
// The catalogue. Read it as: how it is built, then what marks it out.
// ---------------------------------------------------------------------------
const LOOK = {
  // ---- infrastructure ----
  towncenter:  L('hall',  'stone',     'tile',    27, ['banner', 'bell', 'crates']),
  storehouse:  L('gable', 'timber',    'thatch',  17, ['crates', 'sacks', 'doorBig']),
  market:      L('yard',  'timber',    'none',    11, ['stalls', 'sacks', 'banner']),
  granary:     L('gable', 'timber',    'thatch',  20, ['sacks', 'ventSlits']),
  well:        L('round', 'stone',     'none',    8, ['wellHead']),
  tavern:      L('gable', 'timber',    'shingle', 19, ['barrels', 'signBoard', 'chimney', 'smoke']),
  bathhouse:   L('box',   'plaster',   'tile',    19, ['basin', 'steam', 'columns']),
  hospital:    L('box',   'plaster',   'tile',    20, ['crossRed', 'flasks']),
  firestation: L('gable', 'timber',    'tile',    19, ['bell', 'ladder', 'bucket']),
  courthouse:  L('box',   'paleStone', 'slate',   23, ['columns', 'scales']),
  guildhall:   L('gable', 'plaster',   'tile',    22, ['banner', 'hammerSign']),

  // ---- housing ----
  hut:         L('tent',  'timber',    'thatch',  9, ['fireBowl']),
  house:       L('gable', 'plaster',   'thatch',  16, ['doorSmall', 'window']),
  halftimber:  L('gable', 'plaster',   'tile',    20, ['beams', 'window', 'chimney', 'smoke']),
  townhouse:   L('box',   'plaster',   'tile',    27, ['beams', 'windowRow', 'chimney']),
  villa:       L('box',   'marble',    'tile',    25, ['columns', 'windowRow', 'garden']),

  // ---- food ----
  hunter:      L('gable', 'timber',    'thatch',  16, ['antlers', 'hideRack']),
  gatherer:    L('tent',  'timber',    'thatch',  11, ['baskets']),
  fisher:      L('dock',  'timber',    'thatch',  12, ['fishRack', 'net']),
  grainfarm:   L('field', 'timber',    'none',     4, ['cropWheat', 'fieldHut']),
  sheepfarm:   L('field', 'timber',    'none',     4, ['pen', 'sheep', 'fieldHut']),
  mill:        L('round', 'plaster',   'shingle', 23, ['windmill']),
  bakery:      L('gable', 'brick',     'tile',    17, ['ovenMouth', 'chimney', 'smoke', 'breadRack']),
  cattlefarm:  L('field', 'timber',    'none',     4, ['pen', 'cow', 'fieldHut']),
  butcher:     L('gable', 'timber',    'tile',    16, ['meatHooks', 'block']),
  saltworks:   L('yard',  'stone',     'none',    8, ['saltPans', 'saltHeap']),
  smokehouse:  L('box',   'darkwood',  'shingle', 16, ['chimney', 'smoke', 'fishRack']),
  hopfield:    L('field', 'timber',    'none',     4, ['cropPoles', 'fieldHut']),
  brewery:     L('gable', 'brick',     'tile',    20, ['barrels', 'kettle', 'chimney', 'smoke']),
  vineyard:    L('field', 'timber',    'none',     4, ['cropVines', 'fieldHut']),
  winery:      L('gable', 'plaster',   'tile',    19, ['barrels', 'press']),
  herbgarden:  L('field', 'timber',    'none',     4, ['cropHerbs']),
  orchard:     L('field', 'timber',    'none',     4, ['cropTrees']),

  // ---- raw materials ----
  lumberjack:  L('gable', 'timber',    'thatch',  14, ['logs', 'axeBlock', 'sawHorse']),
  sawmill:     L('gable', 'timber',    'shingle', 19, ['logs', 'waterWheel', 'plankStack']),
  quarry:      L('yard',  'stone',     'none',    8, ['rubble', 'crane', 'pickaxe']),
  claypit:     L('yard',  'brick',     'none',     6, ['pit', 'clayHeap', 'pickaxe']),
  sandpit:     L('yard',  'timber',    'none',     6, ['pit', 'sandHeap']),
  peatbog:     L('yard',  'darkwood',  'none',     6, ['peatStacks']),
  charcoal:    L('yard',  'sooty',     'none',    8, ['charMound', 'smoke']),
  coalmine:    L('mine',  'sooty',     'shingle', 16, ['headFrame', 'oreCart', 'coalHeap']),
  ironmine:    L('mine',  'sooty',     'shingle', 16, ['headFrame', 'oreCart', 'oreHeap']),
  coppermine:  L('mine',  'stone',     'shingle', 16, ['headFrame', 'oreCart']),
  goldmine:    L('mine',  'stone',     'shingle', 16, ['headFrame', 'oreCart', 'goldGlint']),
  flaxfield:   L('field', 'timber',    'none',     4, ['cropFlax', 'fieldHut']),

  // ---- craft ----
  pottery:      L('gable', 'brick',    'tile',    16, ['kilnSmall', 'smoke', 'pots']),
  brickworks:   L('yard',  'brick',    'none',    11, ['kilnBig', 'chimney', 'smoke', 'brickStacks']),
  coppersmelter:L('box',   'sooty',    'slate',   17, ['furnaceGlow', 'chimney', 'smoke', 'ingots']),
  ironsmelter:  L('box',   'sooty',    'slate',   20, ['furnaceGlow', 'chimneyBig', 'smoke', 'ingots']),
  goldsmelter:  L('box',   'sooty',    'slate',   19, ['furnaceGlow', 'chimney', 'smoke', 'goldGlint']),
  glassworks:   L('box',   'sooty',    'tile',    19, ['furnaceGlow', 'chimney', 'smoke', 'glassPanes']),
  tannery:      L('yard',  'timber',   'none',    9, ['vats', 'hideRack']),
  weaver:       L('gable', 'plaster',  'tile',    17, ['loom', 'clothLine']),
  tailor:       L('gable', 'plaster',  'tile',    17, ['clothLine', 'spools', 'window']),
  ropery:       L('long',  'timber',   'thatch',  12, ['ropeWalk']),
  sailmaker:    L('gable', 'timber',   'shingle', 19, ['bigSail', 'spools']),
  papermill:    L('gable', 'plaster',  'shingle', 19, ['waterWheel', 'paperSheets']),
  bookbinder:   L('box',   'plaster',  'tile',    17, ['books', 'press']),
  toolmaker:    L('gable', 'stone',    'slate',   17, ['anvil', 'chimney', 'smoke', 'tools']),
  weaponsmith:  L('gable', 'sooty',    'slate',   19, ['anvil', 'chimney', 'smoke', 'swords']),
  armorsmith:   L('gable', 'sooty',    'slate',   19, ['anvil', 'chimney', 'smoke', 'shield']),
  goldsmith:    L('box',   'plaster',  'tile',    17, ['gemDisplay', 'window']),
  apothecary:   L('box',   'plaster',  'tile',    16, ['flasks', 'herbBundle']),
  mint:         L('box',   'paleStone','slate',   20, ['coinPress', 'coinStack', 'columns']),

  // ---- harbour & sea ----
  pier:         L('dock',  'timber',   'none',    8, ['bollard', 'net']),
  fishingharbor:L('dock',  'timber',   'thatch',  14, ['fishRack', 'net', 'boatHull']),
  harbor:       L('dock',  'stone',    'tile',    17, ['crane', 'anchor', 'crates', 'bollard']),
  shipyard:     L('dock',  'timber',   'shingle', 19, ['slipway', 'mast', 'crane']),
  navalyard:    L('dock',  'stone',    'slate',   20, ['slipway', 'mast', 'cannon', 'anchor']),
  lighthouse:   L('tower', 'paleStone','none',    48, ['lantern', 'stripes']),
  tradingpost:  L('gable', 'plaster',  'tile',    19, ['crates', 'spiceSacks', 'scales']),

  // ---- culture ----
  shrine:       L('gable', 'stone',    'shingle', 12, ['idol', 'offering']),
  chapel:       L('gable', 'stone',    'slate',   17, ['steeple', 'cross', 'archWindow']),
  church:       L('hall',  'paleStone','slate',   23, ['steeple', 'cross', 'archWindow', 'bell']),
  monastery:    L('yard',  'paleStone','slate',   17, ['cloister', 'cross', 'garden']),
  cathedral:    L('hall',  'paleStone','lead',    36, ['twinSteeples', 'cross', 'roseWindow', 'buttress']),
  school:       L('gable', 'plaster',  'tile',    17, ['bookSign', 'window']),
  library:      L('box',   'paleStone','tile',    20, ['columns', 'books', 'window']),
  university:   L('hall',  'marble',   'copper',  25, ['dome', 'columns', 'books']),
  theater:      L('round', 'marble',   'none',    20, ['columns', 'masks']),
  monument:     L('obelisk','marble',  'none',    70, ['statue', 'goldGlint']),

  // ---- military ----
  outpost:      L('tower', 'timber',   'shingle', 27, ['battlement', 'lookout']),
  palisade:     L('wall',  'timber',   'none',    14, ['stakes']),
  barracks:     L('hall',  'timber',   'tile',    20, ['banner', 'weaponRack', 'trainingPost']),
  watchtower:   L('tower', 'stone',    'shingle', 36, ['battlement', 'arrowSlits']),
  stonewall:    L('wall',  'stone',    'none',    20, ['crenels']),
  gate:         L('gate',  'stone',    'none',    23, ['crenels', 'portcullis']),
  archery:      L('yard',  'timber',   'thatch',  14, ['targets', 'weaponRack']),
  stable:       L('gable', 'timber',   'thatch',  17, ['paddock', 'hay', 'horseShoe']),
  blacksmith:   L('gable', 'sooty',    'tile',    18, ['anvil', 'chimneyBig', 'smoke', 'weaponRack', 'shield']),
  barbican:     L('tower', 'stone',    'none',    41, ['battlement', 'arrowSlits', 'banner']),
  siegeworkshop:L('yard',  'timber',   'thatch',  16, ['ramFrame', 'logs', 'wheelStack']),
  castle:       L('keep',  'stone',    'slate',   45, ['battlement', 'turrets', 'banner', 'arrowSlits']),
  cannontower:  L('tower', 'stone',    'none',    39, ['battlement', 'cannon']),
  fortress:     L('keep',  'stone',    'slate',   53, ['battlement', 'turrets', 'banner', 'cannon', 'arrowSlits']),
};

const DEFAULT_LOOK = L('box', 'timber', 'thatch', 17, []);
function lookFor(type) { return LOOK[type] || DEFAULT_LOOK; }

// ---------------------------------------------------------------------------
// Geometry helpers. `g` carries the four screen corners of the footprint plus
// the centre and the scale, so props never have to recompute any of it.
// ---------------------------------------------------------------------------
function buildingGeom(b) {
  const top = toScreen(b.x, b.y);
  const right = toScreen(b.x + b.w, b.y);
  const bottom = toScreen(b.x + b.w, b.y + b.h);
  const left = toScreen(b.x, b.y + b.h);
  return {
    top, right, bottom, left,
    cx: (top.x + bottom.x) / 2,
    cy: (top.y + bottom.y) / 2,
    z: Cam.zoom,
    halfW: (right.x - left.x) / 2,
    halfH: (bottom.y - top.y) / 2,
  };
}

function quad(ctx, a, b2, c, d, fill) {
  ctx.beginPath();
  ctx.moveTo(a.x, a.y); ctx.lineTo(b2.x, b2.y);
  ctx.lineTo(c.x, c.y); ctx.lineTo(d.x, d.y);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
}
const up = (p, h) => ({ x: p.x, y: p.y - h });
const mid = (a, b2, t) => ({ x: U.lerp(a.x, b2.x, t === undefined ? 0.5 : t),
                             y: U.lerp(a.y, b2.y, t === undefined ? 0.5 : t) });

// ===========================================================================
// Base shapes
// ===========================================================================
function shapeWalls(ctx, g, h, mat, complete) {
  const m = MAT[mat] || MAT.timber;
  const wl = complete ? m.wall[0] : 'rgba(158,138,96,0.8)';
  const wr = complete ? m.wall[1] : 'rgba(130,112,78,0.8)';
  quad(ctx, g.left, g.bottom, up(g.bottom, h), up(g.left, h), wl);
  quad(ctx, g.bottom, g.right, up(g.right, h), up(g.bottom, h), wr);
  return m;
}

function pyramidRoof(ctx, g, h, ridge, col) {
  const apex = { x: g.cx, y: g.cy - h - ridge };
  const faces = [[g.top, g.right, 18], [g.right, g.bottom, -14],
                 [g.bottom, g.left, -34], [g.left, g.top, 4]];
  for (const [p1, p2, s] of faces) {
    ctx.beginPath();
    ctx.moveTo(p1.x, p1.y - h);
    ctx.lineTo(p2.x, p2.y - h);
    ctx.lineTo(apex.x, apex.y);
    ctx.closePath();
    ctx.fillStyle = shade(col, s);
    ctx.fill();
  }
  return apex;
}

// A ridge roof running along the long axis -- reads as a barn or workshop,
// which is most of the economy.
function gableRoof(ctx, g, h, ridge, col) {
  const a = up(mid(g.top, g.left), h);          // ridge ends sit above two
  const b2 = up(mid(g.right, g.bottom), h);     // opposite wall midpoints
  const ra = { x: a.x, y: a.y - ridge };
  const rb = { x: b2.x, y: b2.y - ridge };
  quad(ctx, up(g.top, h), up(g.right, h), rb, ra, shade(col, 16));
  quad(ctx, up(g.left, h), up(g.bottom, h), rb, ra, shade(col, -26));
  ctx.strokeStyle = 'rgba(0,0,0,0.25)';
  ctx.lineWidth = 1;
  ctx.beginPath(); ctx.moveTo(ra.x, ra.y); ctx.lineTo(rb.x, rb.y); ctx.stroke();
  return { x: (ra.x + rb.x) / 2, y: (ra.y + rb.y) / 2 };
}

function drawShape(ctx, b, g, look, prog, color) {
  const z = g.z;
  const h = look.h * z * prog;
  const complete = b.complete;
  const m = MAT[look.mat] || MAT.timber;
  const roofCol = ROOF[look.roof] || null;
  let apex = { x: g.cx, y: g.cy - h };

  switch (look.shape) {
    case 'field':
      return drawFieldBase(ctx, b, g, color);

    case 'wall': {
      shapeWalls(ctx, g, h, look.mat, complete);
      quad(ctx, up(g.top, h), up(g.right, h), up(g.bottom, h), up(g.left, h), shade(m.wall[0], 14));
      return { x: g.cx, y: g.cy - h };
    }

    case 'gate': {
      shapeWalls(ctx, g, h, look.mat, complete);
      quad(ctx, up(g.top, h), up(g.right, h), up(g.bottom, h), up(g.left, h), shade(m.wall[0], 14));
      // archway punched through the middle
      ctx.fillStyle = 'rgba(24,18,12,0.85)';
      ctx.beginPath();
      ctx.ellipse(g.cx, g.cy - h * 0.25, 7 * z, h * 0.45, 0, 0, Math.PI * 2);
      ctx.fill();
      return { x: g.cx, y: g.cy - h };
    }

    case 'round': {
      const rx = g.halfW * 0.62, ry = g.halfH * 0.62;
      ctx.fillStyle = complete ? m.wall[1] : 'rgba(140,120,86,0.8)';
      ctx.beginPath();
      ctx.moveTo(g.cx - rx, g.cy);
      ctx.lineTo(g.cx - rx, g.cy - h);
      ctx.ellipse(g.cx, g.cy - h, rx, ry, 0, Math.PI, 0, true);
      ctx.lineTo(g.cx + rx, g.cy);
      ctx.ellipse(g.cx, g.cy, rx, ry, 0, 0, Math.PI);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = complete ? m.wall[0] : 'rgba(165,142,100,0.8)';
      ctx.beginPath();
      ctx.ellipse(g.cx - rx * 0.35, g.cy - h * 0.5, rx * 0.55, h * 0.42, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = complete ? shade(m.wall[0], 22) : 'rgba(180,160,110,0.85)';
      ctx.beginPath();
      ctx.ellipse(g.cx, g.cy - h, rx, ry, 0, 0, Math.PI * 2);
      ctx.fill();
      apex = { x: g.cx, y: g.cy - h };
      if (roofCol) {
        ctx.fillStyle = shade(roofCol, 10);
        ctx.beginPath();
        ctx.moveTo(g.cx - rx, g.cy - h);
        ctx.lineTo(g.cx, g.cy - h - 16 * z * prog);
        ctx.lineTo(g.cx + rx, g.cy - h);
        ctx.closePath();
        ctx.fill();
        apex = { x: g.cx, y: g.cy - h - 16 * z * prog };
      }
      return apex;
    }

    case 'tower': {
      const inset = 0.30;
      const t2 = mid(g.top, g.cxPoint || { x: g.cx, y: g.cy }, inset);
      const shrink = (p) => ({ x: U.lerp(p.x, g.cx, inset), y: U.lerp(p.y, g.cy, inset) });
      const T = shrink(g.top), R = shrink(g.right), B = shrink(g.bottom), Lf = shrink(g.left);
      const sg = { top: T, right: R, bottom: B, left: Lf, cx: g.cx, cy: g.cy, z, halfW: g.halfW * (1 - inset), halfH: g.halfH * (1 - inset) };
      shapeWalls(ctx, sg, h, look.mat, complete);
      quad(ctx, up(T, h), up(R, h), up(B, h), up(Lf, h), shade(m.wall[0], 18));
      if (roofCol) {
        apex = pyramidRoof(ctx, sg, h, 14 * z * prog, roofCol);
      } else apex = { x: g.cx, y: g.cy - h };
      apex.sg = sg;
      return apex;
    }

    case 'keep': {
      const shrink = (p, k) => ({ x: U.lerp(p.x, g.cx, k), y: U.lerp(p.y, g.cy, k) });
      const k = 0.18;
      const T = shrink(g.top, k), R = shrink(g.right, k), B = shrink(g.bottom, k), Lf = shrink(g.left, k);
      const sg = { top: T, right: R, bottom: B, left: Lf, cx: g.cx, cy: g.cy, z, halfW: g.halfW * (1 - k), halfH: g.halfH * (1 - k) };
      shapeWalls(ctx, sg, h, look.mat, complete);
      quad(ctx, up(T, h), up(R, h), up(B, h), up(Lf, h), shade(m.wall[0], 16));
      apex = { x: g.cx, y: g.cy - h };
      apex.sg = sg;
      return apex;
    }

    case 'obelisk': {
      const w2 = g.halfW * 0.22;
      ctx.fillStyle = m.wall[1];
      ctx.beginPath();
      ctx.moveTo(g.cx - w2, g.cy);
      ctx.lineTo(g.cx - w2 * 0.35, g.cy - h);
      ctx.lineTo(g.cx, g.cy - h - 10 * z);
      ctx.lineTo(g.cx, g.cy + g.halfH * 0.2);
      ctx.closePath(); ctx.fill();
      ctx.fillStyle = m.wall[0];
      ctx.beginPath();
      ctx.moveTo(g.cx + w2, g.cy);
      ctx.lineTo(g.cx + w2 * 0.35, g.cy - h);
      ctx.lineTo(g.cx, g.cy - h - 10 * z);
      ctx.lineTo(g.cx, g.cy + g.halfH * 0.2);
      ctx.closePath(); ctx.fill();
      return { x: g.cx, y: g.cy - h - 10 * z };
    }

    case 'dock': {
      // a platform on posts, with the hut set back on it
      ctx.fillStyle = complete ? '#7d6446' : 'rgba(150,130,90,0.7)';
      quad(ctx, g.top, g.right, g.bottom, g.left, complete ? '#7d6446' : 'rgba(150,130,90,0.7)');
      ctx.strokeStyle = 'rgba(60,44,28,0.55)';
      ctx.lineWidth = 1;
      for (let i = 1; i < 5; i++) {
        const a = mid(g.top, g.right, i / 5), b3 = mid(g.left, g.bottom, i / 5);
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b3.x, b3.y); ctx.stroke();
      }
      const shrink = (p) => ({ x: U.lerp(p.x, g.cx, 0.34), y: U.lerp(p.y, g.cy, 0.34) });
      const sg = { top: shrink(g.top), right: shrink(g.right), bottom: shrink(g.bottom), left: shrink(g.left),
                   cx: g.cx, cy: g.cy, z, halfW: g.halfW * 0.66, halfH: g.halfH * 0.66 };
      if (h > 1) {
        shapeWalls(ctx, sg, h, look.mat, complete);
        apex = roofCol ? gableRoof(ctx, sg, h, 10 * z * prog, roofCol)
                       : { x: g.cx, y: g.cy - h };
      }
      apex.sg = sg;
      return apex;
    }

    case 'yard': {
      // low perimeter wall, open interior -- workshops and pits
      const wallH = h;
      ctx.fillStyle = complete ? shade(m.wall[1], -8) : 'rgba(140,120,86,0.7)';
      quad(ctx, g.top, g.right, g.bottom, g.left, complete ? 'rgba(72,58,40,0.5)' : 'rgba(120,100,60,0.45)');
      // back walls only, so the yard stays visible
      quad(ctx, g.top, g.right, up(g.right, wallH), up(g.top, wallH), shade(m.wall[0], -6));
      quad(ctx, g.left, g.top, up(g.top, wallH), up(g.left, wallH), shade(m.wall[1], -6));
      ctx.strokeStyle = m.trim;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(g.left.x, g.left.y - wallH);
      ctx.lineTo(g.top.x, g.top.y - wallH);
      ctx.lineTo(g.right.x, g.right.y - wallH);
      ctx.stroke();
      return { x: g.cx, y: g.cy - wallH };
    }

    case 'long':
    case 'gable': {
      shapeWalls(ctx, g, h, look.mat, complete);
      apex = roofCol ? gableRoof(ctx, g, h, (look.shape === 'long' ? 8 : 12) * z * prog, roofCol)
                     : { x: g.cx, y: g.cy - h };
      return apex;
    }

    case 'hall': {
      shapeWalls(ctx, g, h, look.mat, complete);
      apex = roofCol ? gableRoof(ctx, g, h, 17 * z * prog, roofCol) : { x: g.cx, y: g.cy - h };
      return apex;
    }

    case 'tent': {
      const rx = g.halfW * 0.8;
      ctx.fillStyle = complete ? (ROOF[look.roof] || '#9a7a3e') : 'rgba(168,146,104,0.8)';
      ctx.beginPath();
      ctx.moveTo(g.cx - rx, g.cy + g.halfH * 0.25);
      ctx.lineTo(g.cx, g.cy - h - 12 * z * prog);
      ctx.lineTo(g.cx + rx, g.cy + g.halfH * 0.25);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = shade(ROOF[look.roof] || '#9a7a3e', -28);
      ctx.beginPath();
      ctx.moveTo(g.cx, g.cy + g.halfH * 0.25);
      ctx.lineTo(g.cx, g.cy - h - 12 * z * prog);
      ctx.lineTo(g.cx + rx, g.cy + g.halfH * 0.25);
      ctx.closePath();
      ctx.fill();
      return { x: g.cx, y: g.cy - h - 12 * z * prog };
    }

    case 'mine': {
      // hillside with an adit, rather than a house
      ctx.fillStyle = complete ? m.wall[1] : 'rgba(140,120,86,0.75)';
      ctx.beginPath();
      ctx.moveTo(g.left.x, g.left.y);
      ctx.lineTo(g.top.x, g.top.y - h);
      ctx.lineTo(g.right.x, g.right.y);
      ctx.lineTo(g.bottom.x, g.bottom.y);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = shade(m.wall[0], 10);
      ctx.beginPath();
      ctx.moveTo(g.left.x, g.left.y);
      ctx.lineTo(g.top.x, g.top.y - h);
      ctx.lineTo(g.cx, g.cy);
      ctx.closePath();
      ctx.fill();
      // adit mouth
      ctx.fillStyle = '#1d1713';
      ctx.beginPath();
      ctx.ellipse(g.cx, g.cy - h * 0.18, 7 * z, 6 * z, 0, Math.PI, 0);
      ctx.fill();
      ctx.strokeStyle = '#6b5433';
      ctx.lineWidth = 2 * z;
      ctx.beginPath();
      ctx.moveTo(g.cx - 8 * z, g.cy - h * 0.18);
      ctx.lineTo(g.cx - 7 * z, g.cy - h * 0.18 - 8 * z);
      ctx.lineTo(g.cx + 7 * z, g.cy - h * 0.18 - 8 * z);
      ctx.lineTo(g.cx + 8 * z, g.cy - h * 0.18);
      ctx.stroke();
      return { x: g.cx, y: g.cy - h };
    }

    default: {
      shapeWalls(ctx, g, h, look.mat, complete);
      apex = roofCol ? pyramidRoof(ctx, g, h, 13 * z * prog, roofCol) : { x: g.cx, y: g.cy - h };
      return apex;
    }
  }
}

// Fields get furrows and a crop rather than a building.
function drawFieldBase(ctx, b, g, color) {
  ctx.save();
  ctx.beginPath();
  ctx.moveTo(g.top.x, g.top.y); ctx.lineTo(g.right.x, g.right.y);
  ctx.lineTo(g.bottom.x, g.bottom.y); ctx.lineTo(g.left.x, g.left.y);
  ctx.closePath();
  ctx.clip();
  ctx.fillStyle = '#6f5a35';
  ctx.fill();
  ctx.strokeStyle = 'rgba(58,44,24,0.55)';
  ctx.lineWidth = 1.3;
  for (let i = 0; i <= b.w * 3; i++) {
    const a = toScreen(b.x + (i / (b.w * 3)) * b.w, b.y);
    const c = toScreen(b.x + (i / (b.w * 3)) * b.w, b.y + b.h);
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(c.x, c.y); ctx.stroke();
  }
  ctx.restore();
  return { x: g.cx, y: g.cy };
}

if (typeof module !== 'undefined') module.exports = { LOOK, lookFor, buildingGeom };
