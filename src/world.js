// ---------------------------------------------------------------------------
// world.js - map grid, terrain generation, occupancy, fog of war
// ---------------------------------------------------------------------------
'use strict';

const TERRAIN = { GRASS: 0, GRASS2: 1, DIRT: 2, WATER: 3, SAND: 4 };

class World {
  constructor(w, h, seed) {
    this.w = w;
    this.h = h;
    this.seed = seed;
    this.rng = U.makeRng(seed);
    this.terrain = new Uint8Array(w * h);
    this.blocked = new Uint8Array(w * h);      // static obstacles (resources, buildings)
    this.nodeAt = new Int32Array(w * h).fill(-1);
    this.buildingAt = new Int32Array(w * h).fill(-1);
    this.road = new Uint8Array(w * h);          // 0 none, 1 dirt, 2 paved
    this.startPositions = [];
  }

  i(x, y) { return y * this.w + x; }
  inBounds(x, y) { return x >= 0 && y >= 0 && x < this.w && y < this.h; }

  passable(x, y) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return false;
    const i = y * this.w + x;
    if (this.terrain[i] === TERRAIN.WATER) return this.road[i] === 3;   // bridge
    return this.blocked[i] === 0;
  }

  // Ships use their own passability: water, and never blocked by land things.
  navigable(x, y) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return false;
    const i = y * this.w + x;
    return this.terrain[i] === TERRAIN.WATER && this.blocked[i] === 0;
  }

  isCoast(x, y) {
    for (let dx = -1; dx <= 1; dx++) {
      for (let dy = -1; dy <= 1; dy++) {
        const nx = x + dx, ny = y + dy;
        if (this.inBounds(nx, ny) && this.terrain[this.i(nx, ny)] === TERRAIN.WATER) return true;
      }
    }
    return false;
  }

  // can a w x h building footprint be placed with its corner at (x,y)?
  canPlace(x, y, bw, bh, def) {
    const overWater = def && def.overWater;
    for (let j = 0; j < bh; j++) {
      for (let i = 0; i < bw; i++) {
        const tx = x + i, ty = y + j;
        if (!this.inBounds(tx, ty)) return false;
        const k = this.i(tx, ty);
        const water = this.terrain[k] === TERRAIN.WATER;
        if (overWater ? !water : water) return false;
        if (this.blocked[k]) return false;
        if (this.buildingAt[k] >= 0) return false;   // e.g. fields, which don't block movement
        if (this.nodeAt[k] >= 0) return false;
        if (this.road[k] && !overWater) return false;
      }
    }
    // the village square: kept clear so the fire, the benches and the people
    // sitting at them are never built over (entities_building.js)
    if (typeof squareBlocksArea === 'function' && squareBlocksArea(x, y, bw, bh)) return false;
    return true;
  }

  setBlocked(x, y, bw, bh, val) {
    for (let j = 0; j < bh; j++) {
      for (let i = 0; i < bw; i++) {
        if (this.inBounds(x + i, y + j)) this.blocked[this.i(x + i, y + j)] = val ? 1 : 0;
      }
    }
  }

  setBuildingRef(x, y, bw, bh, id) {
    for (let j = 0; j < bh; j++) {
      for (let i = 0; i < bw; i++) {
        if (this.inBounds(x + i, y + j)) this.buildingAt[this.i(x + i, y + j)] = id;
      }
    }
  }

  // find a free tile near (x,y) - spiral search
  findFreeTile(x, y, maxR) {
    x = Math.floor(x); y = Math.floor(y);
    if (this.passable(x, y)) return { x, y };
    maxR = maxR || 12;
    for (let r = 1; r <= maxR; r++) {
      const ring = U.ringTiles(x, y, 1, 1, r);
      for (const t of ring) if (this.passable(t.x, t.y)) return t;
    }
    return null;
  }
}

// ---------------------------------------------------------------------------
// Fog of war per player
// ---------------------------------------------------------------------------
class Fog {
  constructor(w, h) {
    this.w = w; this.h = h;
    this.explored = new Uint8Array(w * h);
    this.visible = new Uint8Array(w * h);   // recomputed each fog tick
  }
  clearVisible() { this.visible.fill(0); }
  reveal(cx, cy, r) {
    const x0 = Math.max(0, Math.floor(cx - r)), x1 = Math.min(this.w - 1, Math.ceil(cx + r));
    const y0 = Math.max(0, Math.floor(cy - r)), y1 = Math.min(this.h - 1, Math.ceil(cy + r));
    const r2 = r * r;
    for (let y = y0; y <= y1; y++) {
      for (let x = x0; x <= x1; x++) {
        const dx = x + 0.5 - cx, dy = y + 0.5 - cy;
        if (dx * dx + dy * dy <= r2) {
          const i = y * this.w + x;
          this.visible[i] = 1;
          this.explored[i] = 1;
        }
      }
    }
  }
  isVisible(x, y) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return false;
    return this.visible[y * this.w + x] === 1;
  }
  isExplored(x, y) {
    if (x < 0 || y < 0 || x >= this.w || y >= this.h) return false;
    return this.explored[y * this.w + x] === 1;
  }
  revealAll() { this.explored.fill(1); this.visible.fill(1); }
}

// ---------------------------------------------------------------------------
// Map generation
// ---------------------------------------------------------------------------
function generateMap(size, seed, numPlayers) {
  const world = new World(size, size, seed);
  const rng = world.rng;
  const W = size, H = size;

  // --- terrain: mild noise, a few dirt patches, small ponds ---------------
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      world.terrain[world.i(x, y)] = rng() < 0.22 ? TERRAIN.GRASS2 : TERRAIN.GRASS;
    }
  }
  const dirtPatches = Math.floor(size / 8);
  for (let p = 0; p < dirtPatches; p++) {
    const cx = U.randInt(rng, 4, W - 5), cy = U.randInt(rng, 4, H - 5);
    const r = U.randInt(rng, 2, 5);
    for (let y = cy - r; y <= cy + r; y++) {
      for (let x = cx - r; x <= cx + r; x++) {
        if (!world.inBounds(x, y)) continue;
        if (U.dist(x, y, cx, cy) <= r * (0.6 + rng() * 0.5)) world.terrain[world.i(x, y)] = TERRAIN.DIRT;
      }
    }
  }

  // Player start positions. Literal offsets rather than cos/sin of computed
  // angles: map generation must be bit-identical on every client in a lockstep
  // match, and trigonometry is not guaranteed identical across JS engines.
  const START_OFFSETS = [
    [[-0.28, -0.28], [0.28, 0.28]],                                   // 2 players
    [[-0.30, -0.22], [0.30, -0.22], [0.00, 0.31]],                    // 3 players
    [[-0.29, -0.29], [0.29, -0.29], [0.29, 0.29], [-0.29, 0.29]],     // 4 players
  ][U.clamp(numPlayers, 2, 4) - 2];
  for (let p = 0; p < numPlayers; p++) {
    const o = START_OFFSETS[p % START_OFFSETS.length];
    world.startPositions.push({
      x: Math.round(W / 2 + o[0] * size),
      y: Math.round(H / 2 + o[1] * size),
    });
  }

  const farFromStarts = (x, y, d) =>
    !world.startPositions.some((sp) => U.dist(sp.x, sp.y, x, y) < d);

  // --- water: a sea along one edge plus a few inland lakes -----------------
  // Harbours, fisheries and salt works all need a coast, so every map gets one.
  const seaEdge = U.randInt(rng, 0, 3);          // 0 N, 1 E, 2 S, 3 W
  const seaDepth = Math.round(size * (0.13 + rng() * 0.07));
  for (let i = 0; i < size; i++) {
    // wavy shoreline from a few summed offsets -- no trigonometry
    let wob = 0;
    for (let k = 1; k <= 3; k++) {
      const t = ((i * k * 37 + seaEdge * 91) % 64) / 64;
      wob += (t - 0.5) * (8 / k);
    }
    const depth = Math.max(2, Math.round(seaDepth + wob));
    for (let d = 0; d < depth; d++) {
      let x, y;
      if (seaEdge === 0) { x = i; y = d; }
      else if (seaEdge === 1) { x = W - 1 - d; y = i; }
      else if (seaEdge === 2) { x = i; y = H - 1 - d; }
      else { x = d; y = i; }
      if (!world.inBounds(x, y)) continue;
      if (!farFromStarts(x, y, 13)) continue;
      world.terrain[world.i(x, y)] = TERRAIN.WATER;
    }
  }
  const lakes = U.randInt(rng, 2, 4);
  for (let l = 0; l < lakes; l++) {
    const cx = U.randInt(rng, 8, W - 9), cy = U.randInt(rng, 8, H - 9);
    if (!farFromStarts(cx, cy, 16)) continue;
    const rx = U.randInt(rng, 3, 7), ry = U.randInt(rng, 3, 6);
    for (let y = cy - ry; y <= cy + ry; y++) {
      for (let x = cx - rx; x <= cx + rx; x++) {
        if (!world.inBounds(x, y) || !farFromStarts(x, y, 13)) continue;
        const nx = (x - cx) / rx, ny = (y - cy) / ry;
        if (nx * nx + ny * ny <= 0.85 + rng() * 0.3) world.terrain[world.i(x, y)] = TERRAIN.WATER;
      }
    }
  }
  // sandy beach wherever land meets water
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const k = world.i(x, y);
      if (world.terrain[k] === TERRAIN.WATER) continue;
      if (world.isCoast(x, y) && rng() < 0.75) world.terrain[k] = TERRAIN.SAND;
    }
  }

  const nodes = [];
  const addNode = (type, x, y) => {
    if (!world.inBounds(x, y)) return null;
    const k = world.i(x, y);
    if (world.blocked[k] || world.terrain[k] === TERRAIN.WATER) return null;
    // Ein Feld traegt einen Knoten. Ohne diese Zeile setzte der Generator
    // Rudeltiere gelegentlich uebereinander -- `nodeAt` kannte dann nur das
    // obere, und sobald das untere wegzog, loeschte es den Eintrag des
    // anderen: ein Reh, auf dessen Feld die Karte kein Reh mehr sah. Nach
    // einem Ladevorgang stand die Karte wieder sauber da, und die Partie lief
    // ab da anders weiter als die gespeicherte.
    if (world.nodeAt[k] >= 0) return null;
    // keep the immediate town-center area clear
    for (const sp of world.startPositions) {
      if (Math.abs(sp.x - x) <= 4 && Math.abs(sp.y - y) <= 4) return null;
    }
    const def = RESOURCE_NODES[type];
    const n = {
      id: nodes.length, kind: 'node', type, x, y,
      amount: def.amount, maxAmount: def.amount, res: def.res,
      dead: false, gatherers: 0,
    };
    // Wer haken schlaegt, sitzt auch nicht in der Feldmitte, wenn man ihn
    // zum ersten Mal sieht -- sonst steht die ganze Karte im Raster.
    if (def.fidget) {
      n.ox = (rng() * 2 - 1) * ANIMAL_FIDGET_RANGE;
      n.oy = (rng() * 2 - 1) * ANIMAL_FIDGET_RANGE;
    }
    nodes.push(n);
    world.nodeAt[k] = n.id;
    if (def.blocks) world.blocked[k] = 1;
    return n;
  };

  const tooCloseToStart = (x, y, d) =>
    world.startPositions.some((sp) => U.dist(sp.x, sp.y, x, y) < d);

  // --- forests -----------------------------------------------------------
  const forestCount = Math.floor((size * size) / 260);
  for (let f = 0; f < forestCount; f++) {
    let fx = U.randInt(rng, 2, W - 3), fy = U.randInt(rng, 2, H - 3);
    if (tooCloseToStart(fx, fy, 9)) continue;
    const blobs = U.randInt(rng, 18, 55);
    let px = fx, py = fy;
    for (let b = 0; b < blobs; b++) {
      addNode('tree', px, py);
      px += U.randInt(rng, -2, 2);
      py += U.randInt(rng, -2, 2);
      px = U.clamp(px, 1, W - 2); py = U.clamp(py, 1, H - 2);
    }
  }

  // --- starting forest near each player ----------------------------------
  for (const sp of world.startPositions) {
    for (let g = 0; g < 2; g++) {
      const dir = U.randomDir(rng);
      const d = 8 + rng() * 4;
      let px = Math.round(sp.x + dir.x * d);
      let py = Math.round(sp.y + dir.y * d);
      for (let b = 0; b < 40; b++) {
        addNode('tree', px, py);
        px = U.clamp(px + U.randInt(rng, -2, 2), 1, W - 2);
        py = U.clamp(py + U.randInt(rng, -2, 2), 1, H - 2);
      }
    }
  }

  // --- gold & stone clusters --------------------------------------------
  const cluster = (type, count, minD) => {
    for (let c = 0; c < count; c++) {
      let x = U.randInt(rng, 3, W - 4), y = U.randInt(rng, 3, H - 4);
      if (tooCloseToStart(x, y, minD)) continue;
      const n = U.randInt(rng, 3, 6);
      for (let i = 0; i < n; i++) {
        addNode(type, x + U.randInt(rng, -1, 1), y + U.randInt(rng, -1, 1));
      }
    }
  };
  // Ore and mineral fields. Everything a production chain can start from has
  // to exist somewhere, otherwise whole branches of the tree are unreachable.
  cluster('stone',     Math.floor(size / 6), 11);
  cluster('clay',      Math.floor(size / 7), 10);
  cluster('sand',      Math.floor(size / 9), 12);
  cluster('coal',      Math.floor(size / 8), 13);
  cluster('ironore',   Math.floor(size / 8), 14);
  cluster('copperore', Math.floor(size / 9), 12);
  cluster('goldore',   Math.floor(size / 11), 16);

  // guaranteed close gold + stone for every player
  for (const sp of world.startPositions) {
    const place = (type, count, dist) => {
      const dir = U.randomDir(rng);
      const bx = Math.round(sp.x + dir.x * dist);
      const by = Math.round(sp.y + dir.y * dist);
      for (let i = 0; i < count; i++) addNode(type, bx + U.randInt(rng, -1, 1), by + U.randInt(rng, -1, 1));
    };
    // Guaranteed starting deposits so no player is locked out of a chain.
    place('stone', 6, 9);
    place('clay', 5, 8);
    place('copperore', 4, 12);
    place('coal', 4, 14);
    place('ironore', 5, 16);
    place('sand', 4, 13);
    place('goldore', 3, 19);
  }

  // --- food near each start ---------------------------------------------
  for (const sp of world.startPositions) {
    // berry patch
    const dir = U.randomDir(rng);
    const bx = Math.round(sp.x + dir.x * 7);
    const by = Math.round(sp.y + dir.y * 7);
    for (let i = 0; i < 6; i++) addNode('berry', bx + U.randInt(rng, -1, 1), by + U.randInt(rng, -1, 1));
    // sheep right next to the TC
    for (let i = 0; i < 8; i++) {
      const d3 = U.randomDir(rng), d2 = 3 + rng() * 3;
      addNode('sheep', Math.round(sp.x + d3.x * d2), Math.round(sp.y + d3.y * d2));
    }
    // boars
    for (let i = 0; i < 2; i++) {
      const d3 = U.randomDir(rng), d2 = 9 + rng() * 4;
      addNode('boar', Math.round(sp.x + d3.x * d2), Math.round(sp.y + d3.y * d2));
    }
  }

  // --- roaming deer ------------------------------------------------------
  for (let i = 0; i < Math.floor(size / 2.2); i++) {
    const x = U.randInt(rng, 3, W - 4), y = U.randInt(rng, 3, H - 4);
    for (let d = 0; d < 4; d++) addNode('deer', x + U.randInt(rng, -2, 2), y + U.randInt(rng, -2, 2));
  }

  // --- hares -------------------------------------------------------------
  // Deer come in herds and are worth a trip; hares are scattered singly and in
  // ones and twos, so they read as background game rather than an economy the
  // map hands you. Three times as many spots as deer, one or two per spot.
  for (let i = 0; i < Math.floor(size / 0.75); i++) {
    const x = U.randInt(rng, 2, W - 3), y = U.randInt(rng, 2, H - 3);
    const n = 1 + (rng() < 0.35 ? 1 : 0);
    for (let d = 0; d < n; d++) addNode('hare', x + U.randInt(rng, -1, 1), y + U.randInt(rng, -1, 1));
  }

  return { world, nodes };
}

if (typeof module !== 'undefined') module.exports = { World, Fog, TERRAIN, generateMap };
