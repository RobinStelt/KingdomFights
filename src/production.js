// ---------------------------------------------------------------------------
// production.js - the Anno layer: storage networks, staffing, production
// chains, population needs and taxes.
//
// A producing building runs only when all four conditions hold:
//   1. it is inside the radius of a storage building  (status 'nostorage')
//   2. free residents are available to staff it       (status 'nostaff')
//   3. its site requirement is satisfied              (status 'nosite')
//   4. its inputs are in stock                        (status 'noinput')
// The status is surfaced in the UI, because "my chain stopped and I don't know
// why" is the single most frustrating failure mode in a game like this.
//
// Everything here is deterministic: fixed dt, no Math.random, integer-free but
// order-stable iteration over G.buildings.
// ---------------------------------------------------------------------------
'use strict';

const PROD_TICK = 0.25;            // seconds between economy updates
const BASE_STOCK_CAP = 400;
const STOCK_CAP_PER_STORE = 300;

// ---------------------------------------------------------------------------
function playerStockCap(p) {
  return BASE_STOCK_CAP + p.storeCount * STOCK_CAP_PER_STORE;
}

// Adds goods, respecting the warehouse cap. Returns what actually fitted.
function addStock(p, res, amount) {
  if (amount <= 0) return 0;
  if (res === 'coins') { p.res.coins += amount; return amount; }   // money is never capped
  const cap = playerStockCap(p);
  const room = cap - p.res[res];
  const got = room <= 0 ? 0 : Math.min(amount, room);
  p.res[res] += got;
  return got;
}

function hasInputs(p, inputs, mult) {
  for (const r in inputs) if (p.res[r] < inputs[r] * mult) return false;
  return true;
}
function takeInputs(p, inputs, mult) {
  for (const r in inputs) p.res[r] -= inputs[r] * mult;
}

// ---------------------------------------------------------------------------
// Storage network: which buildings are supplied.
// Recomputed on a slow cadence because it only changes when something is built.
// ---------------------------------------------------------------------------
function rebuildStorageNetwork() {
  const stores = [];
  for (const b of G.buildings) {
    if (b.dead || !b.complete || !b.def.storage) continue;
    const p = G.players[b.owner];
    stores.push({
      owner: b.owner, cx: b.cx, cy: b.cy,
      r: b.def.storage + (p ? p.bonus.storageRadius : 0),
    });
  }
  for (const p of G.players) p.storeCount = 0;
  for (const s of stores) G.players[s.owner].storeCount++;

  for (const b of G.buildings) {
    if (b.dead) continue;
    if (b.def.storage) { b.connected = true; continue; }
    b.connected = false;
    for (const s of stores) {
      if (s.owner !== b.owner) continue;
      if (U.dist(s.cx, s.cy, b.cx, b.cy) <= s.r) { b.connected = true; break; }
    }
  }
}

// ---------------------------------------------------------------------------
// Site requirements. Extraction buildings need something to extract from.
// ---------------------------------------------------------------------------
// Above this much of every product, a works idles rather than burning its
// inputs into a stockpile nobody is waiting for.
const STOCK_FULL = 500;


function siteSatisfied(b) {
  const site = b.def.site;
  if (!site) return true;
  if (site === 'fertile') return true;                 // checked at placement
  if (site === 'coast' || site === 'water') return true;
  if (site.startsWith('node:')) {
    const want = site.slice(5);
    return !!findSiteNode(b, want);
  }
  return true;
}

// The node an extraction building is currently working, cached and revalidated.
function findSiteNode(b, want) {
  if (b.siteNodeId != null) {
    const n = G.nodes[b.siteNodeId];
    if (n && !n.dead && nodeMatches(n, want)) return n;
    b.siteNodeId = null;
  }
  const r = b.def.siteRadius || 6;
  let best = null, bd = r;
  for (const n of G.nodes) {
    if (n.dead || !nodeMatches(n, want)) continue;
    const d = U.dist(n.x + 0.5, n.y + 0.5, b.cx, b.cy);
    if (d < bd) { bd = d; best = n; }
  }
  if (best) b.siteNodeId = best.id;
  return best;
}

function nodeMatches(n, want) {
  if (want === 'animal') return isAnimalNode(n.type);
  if (want === 'herb') return n.type === 'berry' || n.type === 'herb';
  return n.type === want;
}

// Is any tile of the footprint next to a road? Roads speed logistics.
function touchesRoad(b) {
  const w = G.world;
  for (let x = b.x - 1; x <= b.x + b.w; x++) {
    for (let y = b.y - 1; y <= b.y + b.h; y++) {
      if (!w.inBounds(x, y)) continue;
      if (w.road[w.i(x, y)]) return true;
    }
  }
  return false;
}

// ---------------------------------------------------------------------------
// The economy update.
// ---------------------------------------------------------------------------
function updateEconomy(dt) {
  G.prodTimer -= dt;
  if (G.prodTimer > 0) return;
  const step = PROD_TICK;
  G.prodTimer += PROD_TICK;

  G.netTimer = (G.netTimer || 0) - PROD_TICK;
  if (G.netTimer <= 0) { G.netTimer = 2.0; rebuildStorageNetwork(); }

  for (const p of G.players) {
    p.residents = 0;
    p.workersFree = 0;
    p.popByClass = p.popByClass || {};
    for (const c of POP_CLASSES) p.popByClass[c.key] = 0;
    p.happinessBonus = 0;
    p.prodBonusLocal = 0;
  }

  // --- pass 1: housing, happiness sources ---------------------------------
  for (const b of G.buildings) {
    if (b.dead || !b.complete) continue;
    const p = G.players[b.owner];
    if (b.def.happiness) p.happinessBonus += b.def.happiness;
    if (b.def.pop && b.def.popClass) {
      b.residents = b.residents === undefined ? Math.min(2, b.def.pop) : b.residents;
      p.residents += b.residents;
      p.popByClass[b.def.popClass] += b.residents;
    } else if (b.def.pop) {
      p.residents += b.def.pop;          // the town centre houses people too
    }
  }

  // --- pass 1b: population growth headroom ---------------------------------
  // `p.residents` above is capacity a house has grown into; `residentsReady`
  // is how much of that is not yet a body on the map. Turning it into one is
  // the player's call (the "Dorfbewohner erstellen" button on the town
  // centre, CMD.SPAWN_RESIDENT in commands.js) -- a tick never spawns one on
  // its own, or "created at the town centre" would just be scenery.
  for (const p of G.players) {
    if (p.defeated) { p.residentsReady = 0; continue; }
    let have = 0;
    for (const u of G.units) if (!u.dead && u.owner === p.id && u.freeResident) have++;
    p.residentsReady = Math.max(0, Math.floor(p.residents) - have);
  }

  // --- pass 2: population needs, satisfaction, taxes ----------------------
  for (const p of G.players) {
    let satisfiedTotal = 0, weightTotal = 0, taxIncome = 0;
    p.needState = {};
    for (const c of POP_CLASSES) {
      const n = p.popByClass[c.key] || 0;
      if (n <= 0) continue;
      let classSat = 0, weightSum = 0;
      for (const need of c.needs) {
        const want = need.per * n * step;
        if (want <= 0) continue;
        const w = need.w || 1;
        // People eat whatever there is most of. Draining the list in order
        // meant a good an age needs as a *stock* could never accumulate: every
        // loaf the bakery made went straight into the same mouths that had
        // thirteen hundred meat lying beside them, so the hundred bread the
        // Iron Age costs was unreachable for ever. Ties keep the listed order,
        // so this stays bit-exact across clients.
        const listed = need.any || [need.res];
        const from = listed.length > 1
          ? listed.map((r, i) => [r, i])
            .sort((a, b) => (p.res[b[0]] - p.res[a[0]]) || (a[1] - b[1]))
            .map((e) => e[0])
          : listed;
        let left = want;
        for (const r of from) {
          if (left <= 0) break;
          const take = Math.min(left, p.res[r]);
          if (take <= 0) continue;
          p.res[r] -= take;
          left -= take;
          const st = p.needState[r] || { want: 0, got: 0 };
          st.got += take;
          p.needState[r] = st;
        }
        const first = listed[0];
        const st0 = p.needState[first] || { want: 0, got: 0 };
        st0.want += want;
        p.needState[first] = st0;
        classSat += ((want - left) / want) * w;
        weightSum += w;
      }
      classSat = weightSum > 0 ? classSat / weightSum : 1;
      satisfiedTotal += classSat * n;
      weightTotal += n;
      taxIncome += n * c.tax * classSat * step;
    }
    p.satisfaction = weightTotal > 0 ? satisfiedTotal / weightTotal : 1;
    p.happiness = U.clamp(40 + p.happinessBonus + (p.satisfaction - 0.5) * 80, 0, 100);
    const taxMul = 1 + p.bonus.taxBonus + (p.happiness - 50) / 200;
    addStock(p, 'coins', taxIncome * Math.max(0.2, taxMul));
  }

  // --- pass 3: houses grow or shrink -------------------------------------
  for (const b of G.buildings) {
    if (b.dead || !b.complete || !b.def.pop || !b.def.popClass) continue;
    const p = G.players[b.owner];
    // Unmet needs stall growth and cause a slow decline -- they never empty a
    // town, because an empty town can never staff its way out of the problem.
    const f = p.satisfaction > 0.72 ? 1
            : p.satisfaction > 0.45 ? 0.75
            : p.satisfaction > 0.20 ? 0.5
            : 0.3;
    const target = Math.max(1, Math.ceil(b.def.pop * f));
    if (b.residents < target) b.residents = Math.min(target, b.residents + 0.35 * step);
    else if (b.residents > target) b.residents = Math.max(target, b.residents - 0.5 * step);
  }

  // --- pass 4: staffing ---------------------------------------------------
  // Workshops are staffed by hand (see setWorkers); here we only total it up.
  // A partly staffed workshop runs proportionally slower rather than stopping,
  // so pulling one person out of a bakery is a decision, not a catastrophe.
  // `syncWorkerIds` also catches a worker who died or got a direct order
  // elsewhere, so `b.workers` never drifts from who is actually standing there.
  for (const p of G.players) { p.workersUsed = 0; p.unitPop = p.unitPop || 0; }
  for (const b of G.buildings) {
    if (b.dead || !b.complete) continue;
    const need = b.def.workers || 0;
    if (need <= 0) { b.staffed = true; continue; }
    const p = G.players[b.owner];
    syncWorkerIds(b);
    while (b.workerIds.length > need) releaseWorker(b);
    p.workersUsed += b.workers;
    b.staffed = b.workers > 0;
  }
  for (const p of G.players) {
    p.pop = (p.unitPop || 0) + p.workersUsed;
    p.workersFree = Math.max(0, Math.floor(p.residents) - p.pop);
  }

  // --- pass 5: production -------------------------------------------------
  for (const b of G.buildings) {
    if (b.dead || !b.complete) continue;
    const def = b.def;
    if (!def.outputs && !def.inputs) { b.status = null; continue; }
    const p = G.players[b.owner];

    if (!b.connected) { b.status = 'nostorage'; continue; }
    if (def.workers && !b.workers) { b.status = 'nostaff'; continue; }

    let siteNode = null;
    if (def.site && def.site.startsWith('node:')) {
      siteNode = findSiteNode(b, def.site.slice(5));
      if (!siteNode) { b.status = 'nosite'; continue; }
    }

    // rate modifiers
    let speed = (1 + p.bonus.prodBonus) * (p.ecoMul || 1);
    if (def.farmField) speed += p.bonus.farmBonus;
    if (def.key.indexOf('smelter') >= 0) speed += p.bonus.smeltBonus;
    if (def.key === 'mint') speed += p.bonus.mintBonus;
    if (b.roadT === undefined || b.roadT <= 0) { b.road = touchesRoad(b); b.roadT = 4; }
    b.roadT -= step;
    if (b.road) speed += 0.10;                     // logistics on a road
    if (def.workers) speed *= b.workers / def.workers;   // half a crew, half the output
    speed = Math.max(0.02, speed);

    // A works with a full warehouse stops. Without this a downstream industry
    // eats its input for ever: the toolmaker held iron at nought while five
    // hundred tools sat in store, and the age that costs iron stayed out of
    // reach. It also frees the inputs for whoever else wants them.
    if (def.outputs && def.inputs) {
      let allFull = true;
      for (const r in def.outputs) {
        if ((p.res[r] || 0) < STOCK_FULL) { allFull = false; break; }
      }
      if (allFull) { b.status = 'full'; continue; }
    }

    if (def.inputs && !hasInputs(p, def.inputs, 1)) { b.status = 'noinput'; continue; }

    b.status = 'ok';
    b.prog = (b.prog || 0) + (step * speed) / def.cycle;
    if (b.prog < 1) continue;
    b.prog -= 1;

    if (def.inputs) {
      if (!hasInputs(p, def.inputs, 1)) { b.prog = 0; b.status = 'noinput'; continue; }
      takeInputs(p, def.inputs, 1);
    }
    if (def.outputs) {
      for (const r in def.outputs) {
        let amt = def.outputs[r];
        if (siteNode) {                              // extraction depletes the map
          amt = Math.min(amt, siteNode.amount);
          siteNode.amount -= amt;
          if (siteNode.amount <= 0.01) { killNode(siteNode); b.siteNodeId = null; }
        }
        const got = addStock(p, r, amt);
        p.stats.produced[r] = (p.stats.produced[r] || 0) + got;
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Placement rules that depend on the surroundings rather than the tile itself.
// ---------------------------------------------------------------------------
function siteOkAt(type, tx, ty) {
  const def = BUILDINGS[type];
  if (!def.site) return true;
  const w = G.world;
  const cx = tx + def.w / 2, cy = ty + def.h / 2;

  if (def.site === 'coast') {
    for (let x = tx - 2; x <= tx + def.w + 1; x++) {
      for (let y = ty - 2; y <= ty + def.h + 1; y++) {
        if (w.inBounds(x, y) && w.terrain[w.i(x, y)] === TERRAIN.WATER) return true;
      }
    }
    return false;
  }
  if (def.site === 'fertile') {
    let good = 0, total = 0;
    for (let x = tx; x < tx + def.w; x++) {
      for (let y = ty; y < ty + def.h; y++) {
        if (!w.inBounds(x, y)) continue;
        total++;
        const t = w.terrain[w.i(x, y)];
        if (t === TERRAIN.GRASS || t === TERRAIN.GRASS2) good++;
      }
    }
    return total > 0 && good / total >= 0.75;
  }
  if (def.site.startsWith('node:')) {
    const want = def.site.slice(5);
    const r = def.siteRadius || 6;
    for (const n of G.nodes) {
      if (n.dead || !nodeMatches(n, want)) continue;
      if (U.dist(n.x + 0.5, n.y + 0.5, cx, cy) <= r) return true;
    }
    return false;
  }
  return true;
}

// Why a building cannot be placed, in words the player can act on.
function placementProblem(type, tx, ty) {
  const def = BUILDINGS[type];
  const p = G.players[G.humanId];
  if (def.age > p.age) return `Benötigt ${AGES[def.age].name}`;
  if (def.needs) {
    for (const req of def.needs) {
      if (!hasBuilding(G.humanId, req)) return `Benötigt: ${BUILDINGS[req].name}`;
    }
  }
  if (!canAfford(p, def.cost)) return 'Nicht genug Waren';
  if (!G.world.canPlace(tx, ty, def.w, def.h, def)) return 'Kein Platz';
  if (!siteOkAt(type, tx, ty)) {
    if (def.site === 'coast') return 'Muss ans Wasser gebaut werden';
    if (def.site === 'fertile') return 'Braucht fruchtbaren Boden';
    if (def.site && def.site.startsWith('node:')) {
      const want = def.site.slice(5);
      const names = { tree: 'Wald', stone: 'Felsen', clay: 'Tonvorkommen', sand: 'Sandvorkommen',
        ironore: 'Eisenvorkommen', copperore: 'Kupfervorkommen', goldore: 'Goldvorkommen',
        coal: 'Kohlevorkommen', animal: 'Wild', herb: 'Kräuter' };
      return `Braucht ${names[want] || want} in der Nähe`;
    }
  }
  return null;
}

function statusText(b) {
  switch (b.status) {
    case 'full': return 'Lager voll — die Produktion ruht';
    case 'nostorage': return 'nicht an ein Lager angebunden';
    case 'nostaff':   return 'keine freie Bevölkerung';
    case 'nosite':    return 'Vorkommen erschöpft';
    case 'noinput':   return 'Waren fehlen';
    case 'ok':        return 'in Betrieb';
    default:          return null;
  }
}

if (typeof module !== 'undefined') {
  module.exports = { updateEconomy, rebuildStorageNetwork, siteOkAt, addStock };
}
