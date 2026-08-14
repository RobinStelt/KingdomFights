// ---------------------------------------------------------------------------
// entities_stats.js - combat stats with player bonuses applied, damage
// calculation and the fallout of applying it (death, corpses, rubble).
// ---------------------------------------------------------------------------
'use strict';

function atkOf(e) {
  const p = G.players[e.owner];
  const d = e.def;
  let a = d.atk || 0;
  if (e.kind === 'unit' && d.atk) a += d.ranged ? p.bonus.rangedAtk : p.bonus.meleeAtk;
  return a;
}
function rangeOf(e) {
  const d = e.def;
  let r = d.range || 0;
  if (d.ranged && e.kind === 'unit') r += G.players[e.owner].bonus.rangedRange;
  return r;
}
function armorOf(e, pierce) {
  const p = G.players[e.owner];
  const d = e.def;
  if (e.kind === 'building') return pierce ? (d.parmor || 0) : (d.armor || 0);
  let v = pierce ? (d.parmor || 0) : (d.armor || 0);
  if (e.type === 'villager') { if (pierce) v += p.bonus.villagerParmor; }
  else v += pierce ? p.bonus.pierceArmor : p.bonus.meleeArmor;
  return v;
}
function speedOf(u) {
  let s = u.def.speed;
  if (u.type === 'villager') s += G.players[u.owner].bonus.villagerSpeed;
  return s;
}

function classesOf(e) {
  const out = [];
  if (e.kind === 'building') { out.push('building'); return out; }
  const d = e.def;
  if (d.cavalry) out.push('cavalry');
  if (d.siege) out.push('siege');
  if (d.ranged && !d.siege) out.push('archerLine');
  return out;
}

function damageOf(attacker, target) {
  const d = attacker.def;
  let dmg = atkOf(attacker);
  if (d.bonusVs) {
    for (const cls of classesOf(target)) if (d.bonusVs[cls]) dmg += d.bonusVs[cls];
  }
  const pierce = !!d.ranged;
  dmg -= armorOf(target, pierce);
  return Math.max(1, dmg);
}

function applyDamage(target, dmg, attacker) {
  if (target.dead) return;
  target.hp -= dmg;
  if (target.kind === 'unit') {
    target.lastAttacker = attacker || null;
    target.aggroT = 4;
    // idle villagers/soldiers being hit will retaliate or flee
    if (target.order.type === 'idle' && attacker && !target.def.siege) {
      target.order = { type: target.type === 'villager' ? 'flee' : 'attack', target: attacker.id, tkind: attacker.kind };
    }
  }
  if (target.hp <= 0) killEntity(target, attacker);
}

function killEntity(e, killer) {
  if (e.dead) return;
  if (e.kind === 'unit') {
    e.dead = true;
    G.players[e.owner].stats.lost++;
    if (killer) G.players[killer.owner].stats.killed++;
    addEffect('corpse', e.x, e.y, 6, G.players[e.owner].color);
    recomputePop(G.players[e.owner]);
  } else {
    addEffect('rubble', e.cx, e.cy, 10, '#555');
    removeBuilding(e);
  }
  G.dirtySelection = true;
}

function addEffect(type, x, y, life, color, extra) {
  G.effects.push(Object.assign({ type, x, y, life, maxLife: life, color }, extra || {}));
}
