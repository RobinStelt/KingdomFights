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
