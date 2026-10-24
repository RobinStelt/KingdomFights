// ---------------------------------------------------------------------------
// entities_combat.js - the attack order: closing to range, striking or
// firing, and stepping projectiles (including their splash) to impact.
// ---------------------------------------------------------------------------
'use strict';

function updateAttack(u, dt) {
  const o = u.order;
  const t = getEntity(o.target, o.tkind);
  if (!t) {
    // pick the next nearby enemy so a fight doesn't stop after one kill
    const nxt = findEnemyNear(u, 7);
    if (nxt && u.def.atk) { o.target = nxt.id; o.tkind = nxt.kind; return; }
    u.order = { type: 'idle' };
    return;
  }
  const rng = rangeOf(u) + (t.kind === 'building' ? 0.4 : 0);
  const d = edgeDistance(u, t);
  if (d > rng) {
    const c = entityCenter(t);
    approach(u, c.x, c.y, Math.max(0.5, rng * 0.9), dt);
    return;
  }
  u.path = null;
  u.stallT = 0;                    // in range and swinging: not stuck, just still
  const c = entityCenter(t);
  u.facing = Math.atan2(c.y - u.y, c.x - u.x);
  u.cooldown -= dt;
  if (u.cooldown <= 0) {
    u.cooldown = u.def.rate;
    if (u.def.ranged) {
      fireProjectile(u, t);
    } else {
      applyDamage(t, damageOf(u, t), u);
      addEffect('hit', c.x, c.y, 0.25, '#fff');
    }
  }
}

function fireProjectile(src, target) {
  const c = entityCenter(target);
  G.projectiles.push({
    x: src.x, y: src.y, tx: c.x, ty: c.y,
    targetId: target.id, tkind: target.kind, owner: src.owner,
    dmg: damageOf(src, target), splash: src.def.splash || 0,
    speed: src.def.siege ? 6 : 9, t: 0, srcDef: src.def, srcOwner: src.owner,
    total: U.dist(src.x, src.y, c.x, c.y) / (src.def.siege ? 6 : 9),
  });
}

function updateProjectiles(dt) {
  const arr = G.projectiles;
  for (let i = arr.length - 1; i >= 0; i--) {
    const p = arr[i];
    p.t += dt;
    const tgt = getEntity(p.targetId, p.tkind);
    if (tgt) { const c = entityCenter(tgt); p.tx = c.x; p.ty = c.y; }
    if (p.t >= p.total) {
      if (p.splash > 0) {
        nearbyUnits(p.tx, p.ty, p.splash + 1, _scratch);
        for (const o of _scratch) {
          if (o.dead) continue;
          if (U.dist(o.x, o.y, p.tx, p.ty) <= p.splash) {
            applyDamage(o, Math.max(1, Math.floor(p.dmg * 0.7)), { owner: p.owner, def: p.srcDef, kind: 'unit' });
          }
        }
        addEffect('boom', p.tx, p.ty, 0.4, '#ffb347');
      }
      if (tgt) applyDamage(tgt, p.dmg, { owner: p.owner, def: p.srcDef, kind: 'unit' });
      arr.splice(i, 1);
    }
  }
}

function findEnemyForBuilding(b, range) {
  let best = null, bd = range;
  nearbyUnits(b.cx, b.cy, range + 2, _scratch);
  for (const o of _scratch) {
    if (o.dead || o.owner === b.owner || o.owner === G.GAIA) continue;
    const d = edgeDistance(o, b);
    if (d < bd) { bd = d; best = o; }
  }
  return best;
}
