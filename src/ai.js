// ---------------------------------------------------------------------------
// ai.js - the computer opponent
//
// With a production-chain economy the old "gather four resources, build army"
// loop is not enough: the bot has to cope with a bakery standing idle because
// the mill has no grain. It therefore works from an ordered build plan per age
// and asks, each think, the same question the player does -- what is the first
// thing on my list that I can actually build right now?
// ---------------------------------------------------------------------------
'use strict';

// `ecoMul` scales the bot's whole economy -- gathering and production alike.
// Without it "easy" was only a slower thinker, not a weaker opponent: it still
// staffed every workshop perfectly and never wasted a villager, which is more
// than a human managing the same town for the first time will do.
//
// `firstAttackAge` is the age before which the bot will not march out at all.
// Being rushed in the Bronze Age while still working out the bread chain is
// not a difficulty setting, it is just losing.
const AI_DIFFICULTY = {
  easy: {
    villTarget: [8, 11, 14, 18, 22, 26, 30, 34], armyPush: [6, 12, 16, 22, 26, 30, 34, 40],
    thinkEvery: 1.6, aggression: 0.45, ecoMul: 0.55, firstAttackAge: 3, firstAttackT: 480,
  },
  standard: {
    villTarget: [14, 18, 24, 30, 36, 42, 48, 54], armyPush: [5, 9, 13, 17, 21, 26, 32, 38],
    thinkEvery: 0.9, aggression: 1.0, ecoMul: 0.85, firstAttackAge: 2, firstAttackT: 260,
  },
  hard: {
    villTarget: [18, 24, 32, 40, 48, 56, 64, 72], armyPush: [6, 10, 16, 22, 28, 34, 42, 50],
    thinkEvery: 0.6, aggression: 1.4, ecoMul: 1.0, firstAttackAge: 1, firstAttackT: 110,
  },
};

// What the bot wants standing, in order. Each entry is [building, how many].
const BUILD_PLAN = [
  // stone age
  ['hut', 3], ['lumberjack', 1], ['hunter', 2], ['quarry', 1], ['storehouse', 2],
  ['gatherer', 1], ['fisher', 1], ['hunter', 3], ['hut', 5],
  // bronze
  ['sawmill', 1], ['claypit', 1], ['grainfarm', 1], ['mill', 1], ['house', 3],
  ['coppermine', 1], ['charcoal', 1], ['coppersmelter', 1], ['pottery', 1],
  ['sheepfarm', 1], ['shrine', 1], ['house', 5],
  // iron
  ['market', 1], ['bakery', 1], ['brickworks', 1], ['coalmine', 1], ['ironmine', 1],
  ['barracks', 1], ['cattlefarm', 1], ['saltworks', 1], ['granary', 1], ['watchtower', 2],
  ['sandpit', 1], ['tannery', 1], ['house', 8],
  // dark
  ['ironsmelter', 1], ['toolmaker', 1], ['halftimber', 4], ['school', 1],
  ['archery', 1], ['stable', 1], ['blacksmith', 1], ['weaver', 1], ['hopfield', 1],
  ['herbgarden', 1], ['flaxfield', 1], ['ropery', 1], ['chapel', 1], ['goldmine', 1],
  ['halftimber', 7],
  // feudal
  ['brewery', 1], ['tailor', 1], ['church', 1], ['library', 1], ['weaponsmith', 1],
  ['glassworks', 1], ['apothecary', 1], ['vineyard', 1], ['winery', 1], ['tavern', 1],
  ['goldsmelter', 1], ['halftimber', 12],
  // castle
  ['university', 1], ['papermill', 1], ['bookbinder', 1], ['armorsmith', 1],
  ['townhouse', 4], ['castle', 1], ['harbor', 1], ['siegeworkshop', 1], ['sailmaker', 1],
  ['tradingpost', 1], ['townhouse', 8],
  // renaissance
  ['cathedral', 1], ['mint', 1], ['goldsmith', 1], ['shipyard', 1], ['theater', 1],
  ['courthouse', 1], ['cannontower', 2], ['townhouse', 12],
  // imperial
  ['fortress', 1], ['navalyard', 1], ['villa', 6], ['monument', 1],
];

function makeAI(playerId, difficulty) {
  const diff = AI_DIFFICULTY[difficulty] || AI_DIFFICULTY.standard;
  // the handicap lives on the player so the economy code can see it
  if (G.players[playerId]) G.players[playerId].ecoMul = diff.ecoMul;
  return {
    playerId, diff,
    difficultyName: difficulty || 'standard',
    t: 0, threatT: 0,
    home: null, attackTimer: diff.firstAttackT, scouted: false,
  };
}

function aiCount(ai, type) {
  let n = 0;
  for (const b of G.buildings) if (!b.dead && b.owner === ai.playerId && b.type === type) n++;
  return n;
}
function aiVillagers(ai) {
  const out = [];
  for (const u of G.units) if (!u.dead && u.owner === ai.playerId && u.type === 'villager') out.push(u);
  return out;
}
function aiMilitary(ai) {
  const out = [];
  for (const u of G.units) {
    if (!u.dead && u.owner === ai.playerId && u.type !== 'villager' && !u.def.ship) out.push(u);
  }
  return out;
}

// Extraction buildings go to their deposit, harbours to the coast, everything
// else clusters near home so the storage network still reaches it.
function aiTryBuild(ai, type, vills, atx, aty) {
  const p = G.players[ai.playerId];
  const def = BUILDINGS[type];
  if (!def || def.roadTool) return false;
  if (def.age > p.age) return false;
  if (def.needs) for (const req of def.needs) if (!hasBuilding(ai.playerId, req)) return false;
  if (!canAfford(p, def.cost)) return false;

  let nx = ai.home.x, ny = ai.home.y;
  if (atx !== undefined) {                     // asked for at a specific spot
    nx = atx; ny = aty;
  } else if (def.site && def.site.startsWith('node:')) {
    const want = def.site.slice(5);
    let best = null, bd = 60;
    for (const n of G.nodes) {
      if (n.dead || !nodeMatches(n, want)) continue;
      const d = U.dist(n.x, n.y, ai.home.x, ai.home.y);
      if (d < bd) { bd = d; best = n; }
    }
    if (!best) return false;
    nx = best.x; ny = best.y;
  } else if (def.site === 'coast') {
    const w = G.world;
    let best = null, bd = 70;
    for (let y = 2; y < w.h - 2; y += 2) {
      for (let x = 2; x < w.w - 2; x += 2) {
        if (w.terrain[w.i(x, y)] === TERRAIN.WATER || !w.isCoast(x, y)) continue;
        const d = U.dist(x, y, ai.home.x, ai.home.y);
        if (d < bd) { bd = d; best = { x, y }; }
      }
    }
    if (!best) return false;
    nx = best.x; ny = best.y;
  } else {
    const dir = U.randomDir(G.rng);
    nx += dir.x * (4 + G.rng() * 7);
    ny += dir.y * (4 + G.rng() * 7);
  }

  const spot = findBuildSpot(ai.playerId, nx, ny, type, 16);
  if (!spot) return false;

  let builder = null, bd2 = Infinity;
  for (const v of vills) {
    // Idle residents may pitch in, but not ones already staffing a workshop --
    // otherwise every build order strips a bakery to build the next house.
    if (v.order.type === 'build' || v.order.type === 'work') continue;
    const d = U.dist(v.x, v.y, spot.x, spot.y);
    if (d < bd2) { bd2 = d; builder = v; }
  }
  if (!builder) return false;

  pay(p, def.cost);
  const nb = spawnBuilding(type, ai.playerId, spot.x, spot.y, false);
  builder.order = { type: 'build', target: nb.id };
  builder.path = null;
  return true;
}

// ---------------------------------------------------------------------------
function aiUpdate(ai, dt) {
  const p = G.players[ai.playerId];
  if (p.defeated) return;
  ai.t -= dt;
  ai.attackTimer -= dt;
  ai.threatT -= dt;
  if (ai.t > 0) return;
  ai.t = ai.diff.thinkEvery;

  const tc = G.buildings.find((b) => !b.dead && b.owner === ai.playerId && b.type === 'towncenter');
  if (!ai.home && tc) ai.home = { x: tc.cx, y: tc.cy };
  const home = ai.home || { x: G.world.w / 2, y: G.world.h / 2 };

  const vills = aiVillagers(ai);
  const army = aiMilitary(ai);

  // Before its first attack age the bot defends but never hunts. Otherwise the
  // lone starting scout roams the map on attack-move and cuts down villagers
  // in the Bronze Age -- which reads as a rush even though there is no army.
  p.passive = p.age < ai.diff.firstAttackAge;

  aiManageVillagers(ai, vills);

  // The human player has a button for this (CMD.SPAWN_RESIDENT); the bot just
  // takes every free resident the instant it has one, or every workshop would
  // sit unstaffed forever -- setWorkers only ever hires from this pool.
  if (tc) while (spawnResident(p)) { /* drain residentsReady */ }

  const villTarget = ai.diff.villTarget[p.age];
  if (tc && vills.length < villTarget && tc.queue.length < 2 && p.pop < p.popCap) {
    queueUnit(tc, 'villager');
  }

  // --- work the build plan ----------------------------------------------
  // Scan the whole plan rather than only its head, so one unaffordable entry
  // cannot stall the entire economy behind it.
  // Abandon sites nobody can reach, otherwise three of them jam the whole plan.
  let underway = 0;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== ai.playerId || b.complete) continue;
    if ((b.stallT || 0) > 40) {
      refund(p, b.def.cost);
      for (const u of G.units) {
        if (u.owner === ai.playerId && u.order.type === 'build' && u.order.target === b.id) {
          u.order = { type: 'idle' }; u.path = null; u.planFail = 0;
        }
      }
      killEntity(b, null);
      continue;
    }
    underway++;
  }
  if (underway < 3) {
    // Whatever the next age demands comes first. The plan is a sequence, so
    // left to itself the AI reached the buildings that unlock an age only
    // after everything else in the tier -- and in a fifty minute match it
    // simply never got there. This is the difference between an economy that
    // grows and one that climbs.
    let built = false;
    const nextAge = AGES[p.age + 1];
    for (const req of (nextAge && nextAge.needBuildings) || []) {
      if (aiCount(ai, req) > 0 || BUILDINGS[req].age > p.age) continue;
      if (aiTryBuild(ai, req, vills)) { built = true; break; }
    }
    // And a good the next age is short of deserves another works making it.
    // One sawmill against two hundred settlers and a building site is not a
    // shortage of wood, it is a shortage of sawmills.
    // Only while there is somebody to work in it. Building on spec starved the
    // crews out of the works that were already running -- half the economy
    // ended up 'nostaff' and the age got further away, not nearer.
    if (!built && nextAge && nextAge.cost && p.workersFree >= 3) {
      for (const r in nextAge.cost) {
        if ((p.res[r] || 0) >= nextAge.cost[r]) continue;
        for (const k in BUILDINGS) {
          const d = BUILDINGS[k];
          if (d.roadTool || d.age > p.age || !d.outputs || !(r in d.outputs)) continue;
          if (aiCount(ai, k) >= 4) continue;
          if (aiTryBuild(ai, k, vills)) { built = true; break; }
        }
        if (built) break;
      }
    }
    if (!built) {
      for (let i = 0; i < BUILD_PLAN.length; i++) {
        const type = BUILD_PLAN[i][0], want = BUILD_PLAN[i][1];
        if (BUILDINGS[type].age > p.age) continue;
        if (aiCount(ai, type) >= want) continue;
        if (aiTryBuild(ai, type, vills)) break;
      }
    }
  }

  // More housing only when the existing houses are actually filling up --
  // building on spec while people are unhappy just makes empty shells.
  // An extractor whose deposit is worked out never produces again, and it
  // holds its crew for ever. Tear it down and let the plan rebuild it at a
  // live node -- otherwise the economy quietly dies where it stands as the
  // ground around the first settlement runs out.
  for (const b of G.buildings) {
    if (b.dead || b.owner !== ai.playerId || !b.complete) continue;
    if (b.status !== 'nosite') { b.dryT = 0; continue; }
    b.dryT = (b.dryT || 0) + dt;
    if (b.dryT > 45) {
      refund(p, b.def.cost);
      setWorkers(b, 0);
      killEntity(b, null);
      break;
    }
  }

  // A works outside every storage radius is dead weight: it never runs, and
  // everything downstream of it starves. One unreachable coal mine took the
  // smelter, the brickworks and the toolmaker with it and cost the AI three
  // ages. When that happens, put a storehouse next to it.
  if (underway < 3) {
    let orphan = null;
    for (const b of G.buildings) {
      if (b.dead || b.owner !== ai.playerId || !b.complete) continue;
      if (b.def.workers && b.status === 'nostorage') { orphan = b; break; }
    }
    if (orphan && aiTryBuild(ai, 'storehouse', vills, orphan.cx, orphan.cy)) {
      underway++;
    }
  }

  // ...and a population class the next age asks for is a reason to build
  // houses even when nobody is homeless yet: 48 of 60 settlers is a wall you
  // never climb by waiting.
  const nx = AGES[p.age + 1];
  const shortOfClass = !!(nx && nx.needClass
    && Math.floor(p.popByClass[nx.needClass] || 0) < nx.needPop);
  const housingTight = p.residents >= p.popCap * 0.8 || shortOfClass;
  if ((p.workersFree <= 0 || shortOfClass) && p.residents > 0 && underway < 3 && housingTight) {
    const houseType = p.age >= 7 ? 'villa' : p.age >= 5 ? 'townhouse'
                    : p.age >= 3 ? 'halftimber' : p.age >= 1 ? 'house' : 'hut';
    aiTryBuild(ai, houseType, vills);
  }

  // --- advance the age ---------------------------------------------------
  if (tc && !p.advancing && p.age < AGES.length - 1 && ageBlockers(p).length === 0) {
    advanceAge(tc);
  }

  // --- research ----------------------------------------------------------
  for (const b of G.buildings) {
    if (b.dead || b.owner !== ai.playerId || !b.complete || !b.def.techs || b.queue.length) continue;
    for (const id of b.def.techs) {
      if (p.techs[id]) continue;
      if (queueTech(b, id) === null) break;
    }
  }
  if (tc && tc.queue.length < 2) {
    for (const id of ['loom', 'wheelbarrow', 'irrigation', 'handCart', 'crop_rotation']) {
      if (!p.techs[id] && TECHS[id].age <= p.age && canAfford(p, TECHS[id].cost)) { queueTech(tc, id); break; }
    }
  }

  aiStaffBuildings(ai, p);
  aiTrainArmy(ai, p);
  aiCommandArmy(ai, p, army, home);
}

// Workshops are staffed by hand now, so the bot has to do it too -- and has to
// notice when it has more workshops than people and leave the least useful
// ones idle rather than starving all of them.
function aiStaffBuildings(ai, p) {
  const mine = [];
  for (const b of G.buildings) {
    if (b.dead || b.owner !== ai.playerId || !b.complete || !b.def.workers) continue;
    mine.push(b);
  }
  if (!mine.length) return;

  // priority: food first, then the goods the next age is waiting on
  const rank = (b) => {
    const d = b.def;
    if (d.cat === 'food') return 0;
    if (d.cat === 'raw') return 1;
    if (d.cat === 'craft') return 2;
    return 3;
  };
  mine.sort((a, b) => rank(a) - rank(b) || a.id - b.id);

  for (const b of mine) {
    const want = b.def.workers;
    if ((b.workers || 0) < want && p.workersFree > 0) setWorkers(b, want);
  }
  // if people are short, strip the lowest-priority workshops to feed the rest
  if (p.workersFree <= 0) {
    for (let i = mine.length - 1; i >= 0 && p.workersFree <= 0; i--) {
      const b = mine[i];
      if (b.status === 'noinput' && (b.workers || 0) > 0) setWorkers(b, 0);
    }
  }
}

// ---------------------------------------------------------------------------
// Villagers only handle tier-0 goods now; buildings do the rest. Keep them on
// whatever the stock is shortest of.
function aiManageVillagers(ai, vills) {
  const p = G.players[ai.playerId];
  const WANT = ['wood', 'stone', 'meat', 'herbs', 'clay'];
  const idle = [];
  const counts = {};
  for (const r of WANT) counts[r] = 0;

  for (const v of vills) {
    // Free residents are the workshop-staffing pool (see aiStaffBuildings) --
    // pulling them into gathering here would fight setWorkers over the same
    // people every think tick.
    if (v.freeResident) continue;
    if (v.order.type === 'gather') counts[v.gatherType] = (counts[v.gatherType] || 0) + 1;
    else if (v.order.type !== 'build' && v.order.type !== 'repair') idle.push(v);
  }

  for (const v of idle) {
    let bestRes = 'wood', bestScore = -1e9;
    for (const r of WANT) {
      const score = -(p.res[r] || 0) / 60 - (counts[r] || 0) * 1.4 + (r === 'wood' ? 2 : 0);
      if (score > bestScore) { bestScore = score; bestRes = r; }
    }
    const n = findNearestNode(v.x, v.y, bestRes, 45)
           || findNearestNode(v.x, v.y, 'wood', 50)
           || findNearestNode(v.x, v.y, 'meat', 50);
    if (n) { orderGather(v, n); counts[n.res] = (counts[n.res] || 0) + 1; }
  }
}

function aiTrainArmy(ai, p) {
  const vc = aiVillagers(ai).length;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== ai.playerId || !b.complete || !b.def.trains) continue;
    if (b.type === 'towncenter' || b.queue.length >= 2) continue;
    if (p.pop >= p.popCap) break;
    const options = b.def.trains.filter((t) => UNITS[t] && UNITS[t].age <= p.age && !UNITS[t].ship);
    if (!options.length) continue;
    let choice = null;
    for (let i = options.length - 1; i >= 0; i--) {
      if (canAfford(p, UNITS[options[i]].cost)) { choice = options[i]; break; }
    }
    if (!choice || vc < 10) continue;
    queueUnit(b, choice);
  }
}

function aiCommandArmy(ai, p, army, home) {
  let threat = null, td = 24;
  for (const u of G.units) {
    if (u.dead || u.owner === ai.playerId || u.owner === G.GAIA) continue;
    const d = U.dist(u.x, u.y, home.x, home.y);
    if (d < td) { td = d; threat = u; }
  }
  if (threat) {
    ai.threatT = 25;
    for (const s of army) {
      if (s.order.type === 'attack') continue;
      s.order = { type: 'attack', target: threat.id, tkind: 'unit' };
      s.path = null;
    }
    return;
  }

  if (!ai.scouted) {
    const scout = army.find((u) => u.type === 'scout');
    if (scout && scout.order.type === 'idle') {
      const t = G.world.findFreeTile(
        U.clamp(home.x + (G.rng() - 0.5) * G.world.w * 0.8, 2, G.world.w - 3),
        U.clamp(home.y + (G.rng() - 0.5) * G.world.h * 0.8, 2, G.world.h - 3), 12);
      // plain move, not attack-move: scouting is for looking, not raiding
      if (t) scout.order = { type: 'move', x: t.x + 0.5, y: t.y + 0.5 };
    }
  }

  const combat = army.filter((u) => u.type !== 'scout' || p.age > 3);
  const mayAttack = p.age >= ai.diff.firstAttackAge;
  if (mayAttack && combat.length >= ai.diff.armyPush[p.age] && ai.attackTimer <= 0) {
    const target = aiPickAttackTarget(ai);
    if (target) {
      const c = entityCenter(target);
      for (const s of combat) { s.order = { type: 'attackmove', x: c.x, y: c.y }; s.path = null; }
      ai.attackTimer = 80 / ai.diff.aggression;
    }
  } else {
    for (const s of army) {
      if (s.order.type !== 'idle') continue;
      const gx = home.x + (G.world.w / 2 - home.x) * 0.12;
      const gy = home.y + (G.world.h / 2 - home.y) * 0.12;
      if (U.dist(s.x, s.y, gx, gy) > 7) s.order = { type: 'move', x: gx, y: gy };
    }
  }
}

function aiPickAttackTarget(ai) {
  const home = ai.home;
  let best = null, bd = Infinity;
  for (const b of G.buildings) {
    if (b.dead || b.owner === ai.playerId || G.players[b.owner].defeated) continue;
    let score = U.dist(home.x, home.y, b.cx, b.cy);
    if (b.type === 'towncenter') score *= 0.7;
    if (b.def.trains) score *= 0.85;
    if (score < bd) { bd = score; best = b; }
  }
  return best;
}
