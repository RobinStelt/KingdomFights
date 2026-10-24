// ---------------------------------------------------------------------------
// entities_building.js - the per-building update: training queue, research
// and age-up jobs advancing, and defensive fire from towers/castles.
// ---------------------------------------------------------------------------
'use strict';

function updateBuilding(b, dt) {
  if (b.dead) return;
  if (!b.complete) {
    // how long this site has gone without progress -- an unreachable site
    // would otherwise block the build queue forever
    const prev = b._lastProg === undefined ? -1 : b._lastProg;
    if (b.buildProgress > prev + 0.0001) { b.stallT = 0; b._lastProg = b.buildProgress; }
    else b.stallT = (b.stallT || 0) + dt;
    return;
  }
  const p = G.players[b.owner];

  // training
  if (b.queue.length > 0) {
    const job = b.queue[0];
    if (job.kind === 'unit') {
      if (p.pop < p.popCap || true) {           // pop already reserved on queue
        job.t += dt;
        if (job.t >= job.total) {
          b.queue.shift();
          const spot = spawnPointFor(b);
          const nu = spawnUnit(job.type, b.owner, spot.x, spot.y);
          applyRally(nu, b);
          recomputePop(p);
        }
      }
    } else if (job.kind === 'tech') {
      job.t += dt;
      if (job.t >= job.total) { b.queue.shift(); applyTech(p, job.type); }
    } else if (job.kind === 'age') {
      job.t += dt;
      if (job.t >= job.total) {
        b.queue.shift();
        p.age = job.age;
        p.advancing = false;
        if (b.owner === G.humanId) G.toast(`${AGES[p.age].name} erreicht!`);
        else G.toast(`${p.name} erreicht ${AGES[p.age].name}`, true);
      }
    }
  }

  // defensive fire
  const def = b.def;
  if (def.atk && def.range) {
    const needsGarr = def.needsGarrisonToShoot && b.garrison.length === 0;
    if (!needsGarr) {
      b.cooldown -= dt;
      if (b.cooldown <= 0) {
        const t = findEnemyForBuilding(b, def.range);
        if (t) {
          b.cooldown = def.rate;
          const arrows = 1 + Math.min(b.garrison.length, b.type === 'castle' ? 5 : 3);
          for (let i = 0; i < arrows; i++) {
            const c = entityCenter(t);
            G.projectiles.push({
              x: b.cx, y: b.cy - 0.5, tx: c.x, ty: c.y,
              targetId: t.id, tkind: t.kind, owner: b.owner,
              dmg: Math.max(1, (def.atk + G.players[b.owner].bonus.rangedAtk) - armorOf(t, true)),
              splash: 0, speed: 10, t: -i * 0.08,
              srcDef: { ranged: true }, srcOwner: b.owner,
              total: U.dist(b.cx, b.cy, c.x, c.y) / 10,
            });
          }
        } else b.cooldown = 0.2;
      }
    }
  }
}

// ---------------------------------------------------------------------------
// Der Dorfplatz.
//
// Every finished town centre gets a square beside it: a fire ring with logs
// around it, and that is where residents with nothing to do go and sit. Before
// this they strolled between random buildings (idleWander in
// entities_unit.js), which spread forty idle people over the whole town and
// made a settlement look like an ant hill rather than a village.
//
// The square is a pure function of the world state, never stored on the
// building: every client works out the same spot on the same frame, save.js
// has nothing new to serialise, and an old save gets its square for free.
// ---------------------------------------------------------------------------
// The gap has to clear the seat ring, or half the seats fall inside the hall:
// the pathfinder then dumps those people on a substitute tile somewhere else,
// they never reach the seat they were sent to, and they set off again a few
// seconds later -- a fire nobody ever sits at, and everyone still walking.
const SQUARE_R = 1.9;        // radius of the ring people sit in
const SQUARE_GAP = SQUARE_R + 1.3;   // fire centre, out from the footprint edge
const SQUARE_SEATS = 14;     // beyond this the square is full and the rest stroll

// Tried in this order -- south first, so the square normally lies in front of
// the hall where the camera can see it, and only moves round the back when
// that side is built over or in the water.
const SQUARE_SIDES = [[0, 1], [1, 0], [0, -1], [-1, 0]];

function villageSquare(b) {
  if (!b || b.dead || !b.complete || b.type !== 'towncenter') return null;
  let best = null, bestBad = Infinity;
  for (const s of SQUARE_SIDES) {
    const x = b.cx + s[0] * (b.w / 2 + SQUARE_GAP);
    const y = b.cy + s[1] * (b.h / 2 + SQUARE_GAP);
    const bad = squareBlocked(x, y);
    if (bad >= 0 && bad < bestBad) { bestBad = bad; best = { x, y, b }; }
    if (bestBad === 0) break;                  // nothing beats open ground
  }
  return best;
}

// How much of a square at (x, y) is built over or grown over. -1 means the
// spot is out of the question: something stands where the fire itself would
// be. Otherwise it is the number of blocked tiles further out, and the side
// with the fewest wins.
//
// Demanding a perfectly clear disc was tried first and was wrong. Starts are
// wooded -- every side of a fresh town centre had three or four spruces in it
// -- so the strict rule meant no village square anywhere on the map, and
// everyone went back to strolling between the huts. A few trees standing at
// the edge of the square are a village square in a clearing, which is what
// this ought to look like anyway, and seatSpot() below never seats anyone
// behind one.
const SQUARE_CORE = 1.3;

function squareBlocked(x, y) {
  const w = G.world, R = SQUARE_R + 0.6;
  let bad = 0;
  const x0 = Math.floor(x - R), x1 = Math.floor(x + R);
  const y0 = Math.floor(y - R), y1 = Math.floor(y + R);
  for (let ty = y0; ty <= y1; ty++) {
    for (let tx = x0; tx <= x1; tx++) {
      const d = U.dist(tx + 0.5, ty + 0.5, x, y);
      if (d > R || w.passable(tx, ty)) continue;
      if (d <= SQUARE_CORE) return -1;
      bad++;
    }
  }
  return bad;
}

// Where this particular person sits. Derived from the unit id alone, so a
// villager keeps his place instead of swapping seats every time he is asked,
// and two people rarely land on the same spot -- separate() sorts out the
// ones who do.
function seatSpot(sq, u) {
  const k = (Math.imul(u.id, 2654435761) >>> 0);
  const base = ((k % 997) / 997) * Math.PI * 2;
  const r = SQUARE_R * (0.82 + ((k >>> 10) % 5) * 0.07);
  // Walk on round the ring if that seat is taken by a tree: a seat nobody can
  // reach is a villager who walks, gives up somewhere short of it and sets
  // off again for ever.
  for (let i = 0; i < 8; i++) {
    const a = base + i * (Math.PI * 2 / 8);
    const x = sq.x + Math.cos(a) * r, y = sq.y + Math.sin(a) * r;
    if (G.world.passable(Math.floor(x), Math.floor(y))) return { x, y };
  }
  return { x: sq.x, y: sq.y };
}

// The nearest square of this unit's own town, or null when there is none
// within reach -- or when the one there is has a full ring already, in which
// case the newcomer keeps to the old stroll rather than piling onto the fire.
function squareFor(u) {
  let best = null, bd = Infinity;
  for (const b of G.buildings) {
    if (b.dead || b.owner !== u.owner || b.type !== 'towncenter' || !b.complete) continue;
    const d = U.dist(u.x, u.y, b.cx, b.cy);
    if (d < bd) { bd = d; best = b; }
  }
  if (!best) return null;
  const sq = villageSquare(best);
  if (!sq) return null;
  // Anyone already at the fire keeps his place without counting heads -- that
  // sweep over every unit is only worth doing for the one person deciding
  // whether to walk over, and it is why the check sits behind this line.
  if (U.dist(u.x, u.y, sq.x, sq.y) <= SQUARE_R + 1.2) return sq;
  let seated = 0;
  for (const o of G.units) {
    if (o.dead || o.owner !== u.owner || o.type !== 'villager') continue;
    if (U.dist(o.x, o.y, sq.x, sq.y) <= SQUARE_R + 1.2) seated++;
  }
  return seated < SQUARE_SEATS ? sq : null;
}

// Nothing may be built on the square. Without this the first storehouse the
// player drops next to his town centre lands on top of the fire: the square
// would then move to another side (villageSquare only ever picks open
// ground), and everybody sitting there would get up and troop round the
// building. Called from World.canPlace, so the placement ghost turns red over
// the square on its own.
// Takes the whole footprint rather than one tile: canPlace would otherwise
// work out every square in the world again for each of the sixteen tiles of a
// town centre, and working out a square means reading a disc of ground.
function squareBlocksArea(x, y, bw, bh) {
  for (const b of G.buildings) {
    if (b.dead || b.type !== 'towncenter' || !b.complete) continue;
    const sq = villageSquare(b);
    if (!sq) continue;
    const R = SQUARE_R + 0.7;
    if (sq.x + R < x || sq.x - R > x + bw || sq.y + R < y || sq.y - R > y + bh) continue;
    for (let j = 0; j < bh; j++) {
      for (let i = 0; i < bw; i++) {
        if (U.dist(x + i + 0.5, y + j + 0.5, sq.x, sq.y) <= R) return true;
      }
    }
  }
  return false;
}
