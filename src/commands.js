// ---------------------------------------------------------------------------
// commands.js - the only way the simulation state may be changed from outside
//
// In a lockstep match nothing but commands travels over the wire, so every
// player action has to be a small serialisable object that can be replayed on
// every client at exactly the same tick. Input and UI code therefore never
// touches unit/building state directly -- it builds a command and submits it.
//
// A command is `{ c: <type>, p: <owner slot>, ... }`. Owner is stamped by the
// net layer, never by the sender, so a client cannot order another player's
// units around.
// ---------------------------------------------------------------------------
'use strict';

const CMD = {
  MOVE: 'mv',
  ATTACK_MOVE: 'am',
  TARGET: 'tg',        // contextual right-click on an entity
  GATHER: 'ga',
  BUILD: 'bd',
  STOP: 'st',
  GARRISON: 'gi',
  UNGARRISON: 'go',
  RALLY: 'ry',
  TRAIN: 'tr',
  RESEARCH: 'rs',
  ADVANCE_AGE: 'ag',
  CANCEL_QUEUE: 'cq',
  DELETE: 'dl',
  RESIGN: 'rq',
  ROAD: 'rd',
  WORKERS: 'wk',
  SPAWN_RESIDENT: 'sv',
};

// --- helpers ---------------------------------------------------------------
// Only entities the commanding player actually owns survive this filter, which
// is what makes replaying a remote command safe.
function ownedUnits(cmd) {
  const out = [];
  if (!cmd.u) return out;
  for (const id of cmd.u) {
    const u = G.unitById.get(id);
    if (u && !u.dead && !u.garrisoned && u.owner === cmd.p) out.push(u);
  }
  return out;
}
function ownedBuilding(cmd, id) {
  const b = G.buildingById.get(id === undefined ? cmd.b : id);
  return b && !b.dead && b.owner === cmd.p ? b : null;
}

// Bresenham, so a dragged road is a connected line on every client.
function linePoints(x0, y0, x1, y1) {
  const out = [];
  let x = Math.floor(x0), y = Math.floor(y0);
  const ex = Math.floor(x1), ey = Math.floor(y1);
  const dx = Math.abs(ex - x), dy = Math.abs(ey - y);
  const sx = x < ex ? 1 : -1, sy = y < ey ? 1 : -1;
  let err = dx - dy;
  for (let guard = 0; guard < 400; guard++) {
    out.push({ x, y });
    if (x === ex && y === ey) break;
    const e2 = 2 * err;
    if (e2 > -dy) { err -= dy; x += sx; }
    if (e2 < dx) { err += dx; y += sy; }
  }
  return out;
}

function spreadFormation(units, tx, ty, orderFactory) {
  const n = units.length;
  const cols = Math.ceil(Math.sqrt(n));
  const rows = Math.ceil(n / cols);
  for (let i = 0; i < n; i++) {
    const gx = tx + ((i % cols) - (cols - 1) / 2) * 1.0;
    const gy = ty + (Math.floor(i / cols) - (rows - 1) / 2) * 1.0;
    units[i].order = orderFactory(
      U.clamp(gx, 1, G.world.w - 2),
      U.clamp(gy, 1, G.world.h - 2)
    );
    units[i].path = null;
  }
}

// ---------------------------------------------------------------------------
// Execution. Called from the simulation tick, never directly from input.
// ---------------------------------------------------------------------------
function executeCommand(cmd) {
  const player = G.players[cmd.p];
  if (!player || player.defeated) return;

  switch (cmd.c) {
    case CMD.MOVE: {
      const units = ownedUnits(cmd);
      if (units.length) spreadFormation(units, cmd.x, cmd.y, (x, y) => ({ type: 'move', x, y }));
      break;
    }

    case CMD.ATTACK_MOVE: {
      const units = ownedUnits(cmd).filter((u) => u.def.atk > 0);
      if (units.length) spreadFormation(units, cmd.x, cmd.y, (x, y) => ({ type: 'attackmove', x, y }));
      break;
    }

    case CMD.GATHER: {
      const n = G.nodes[cmd.n];
      if (!n || n.dead) break;
      for (const u of ownedUnits(cmd)) {
        if (u.type === 'villager') orderGather(u, n);
        else { u.order = { type: 'move', x: n.x + 0.5, y: n.y + 0.5 }; u.path = null; }
      }
      break;
    }

    case CMD.TARGET: {
      const t = getEntity(cmd.t, cmd.k);
      if (!t) break;
      const units = ownedUnits(cmd);
      if (t.owner !== cmd.p) {
        // enemy: attack with anything that can, walk there with the rest
        for (const u of units) {
          if (u.def.atk > 0) u.order = { type: 'attack', target: t.id, tkind: t.kind, aggressive: true };
          else { const c = entityCenter(t); u.order = { type: 'move', x: c.x, y: c.y }; }
          u.path = null;
        }
      } else if (t.kind === 'building') {
        for (const u of units) {
          if (!t.complete && u.type === 'villager') u.order = { type: 'build', target: t.id };
          else if (t.def.farm && u.type === 'villager') orderGather(u, t);
          else if (t.hp < t.maxHp && u.type === 'villager') u.order = { type: 'repair', target: t.id };
          else if (t.def.garrison && t.garrison.length < t.def.garrison) u.order = { type: 'garrison', target: t.id };
          else u.order = { type: 'move', x: t.cx, y: t.cy + t.h / 2 + 0.5 };
          u.path = null;
        }
      }
      break;
    }

    case CMD.BUILD: {
      const def = BUILDINGS[cmd.t];
      if (!def || def.roadTool || def.age > player.age) break;
      if (def.needs) {
        let ok = true;
        for (const req of def.needs) if (!hasBuilding(cmd.p, req)) { ok = false; break; }
        if (!ok) break;
      }
      const vills = ownedUnits(cmd).filter((u) => u.type === 'villager');
      if (!vills.length) break;
      if (!G.world.canPlace(cmd.x, cmd.y, def.w, def.h, def)) break;
      if (!siteOkAt(cmd.t, cmd.x, cmd.y)) break;
      if (!canAfford(player, def.cost)) break;
      pay(player, def.cost);
      const b = spawnBuilding(cmd.t, cmd.p, cmd.x, cmd.y, false);
      for (const v of vills) { v.order = { type: 'build', target: b.id }; v.path = null; }
      break;
    }

    case CMD.STOP:
      for (const u of ownedUnits(cmd)) { u.order = { type: 'idle' }; u.path = null; }
      break;

    case CMD.GARRISON: {
      const units = ownedUnits(cmd);
      for (const u of units) {
        let target = cmd.b !== undefined ? ownedBuilding(cmd) : null;
        if (!target) {
          let bd = Infinity;
          for (const b of G.buildings) {
            if (b.dead || b.owner !== cmd.p || !b.complete || !b.def.garrison) continue;
            if (b.garrison.length >= b.def.garrison) continue;
            const d = edgeDistance(u, b);
            if (d < bd) { bd = d; target = b; }
          }
        }
        if (target) { u.order = { type: 'garrison', target: target.id }; u.path = null; }
      }
      break;
    }

    case CMD.UNGARRISON: {
      const b = ownedBuilding(cmd);
      if (b) ungarrison(b);
      break;
    }

    case CMD.RALLY: {
      for (const id of cmd.bs || []) {
        const b = ownedBuilding(cmd, id);
        if (!b || !b.def.trains) continue;
        b.rally = { x: cmd.x, y: cmd.y, k: cmd.k || null, id: cmd.rid, res: cmd.res || null };
      }
      break;
    }

    case CMD.TRAIN: {
      const b = ownedBuilding(cmd);
      if (b && b.complete) queueUnit(b, cmd.t);
      break;
    }

    case CMD.RESEARCH: {
      const b = ownedBuilding(cmd);
      if (b && b.complete) queueTech(b, cmd.t);
      break;
    }

    case CMD.ADVANCE_AGE: {
      const b = ownedBuilding(cmd);
      if (b && b.complete && b.type === 'towncenter') advanceAge(b);
      break;
    }

    case CMD.CANCEL_QUEUE: {
      const b = ownedBuilding(cmd);
      if (b) cancelQueueItem(b, cmd.i);
      break;
    }

    case CMD.DELETE: {
      for (const u of ownedUnits(cmd)) killEntity(u, null);
      if (cmd.b !== undefined) {
        const b = ownedBuilding(cmd);
        // never let a player delete their last town center by accident
        const tcs = G.buildings.filter((x) => !x.dead && x.owner === cmd.p && x.type === 'towncenter');
        if (b && !(b.type === 'towncenter' && tcs.length <= 1)) killEntity(b, null);
      }
      break;
    }

    case CMD.ROAD: {
      // Roads are tiles, not entities: hundreds of them would otherwise drown
      // the entity list and the depth sort.
      const def = BUILDINGS[cmd.t];
      if (!def || !def.roadTool) break;
      if (def.age > player.age) break;
      const kind = def.roadTool;
      const w = G.world;
      const pts = linePoints(cmd.x0, cmd.y0, cmd.x1, cmd.y1);
      for (const pt of pts) {
        if (!w.inBounds(pt.x, pt.y)) continue;
        const k = w.i(pt.x, pt.y);
        const water = w.terrain[k] === TERRAIN.WATER;
        if (kind === 3 ? !water : water) continue;      // bridges on water only
        if (w.blocked[k] || w.buildingAt[k] >= 0 || w.nodeAt[k] >= 0) continue;
        if (w.road[k] === kind) continue;
        if (!canAfford(player, def.cost)) break;
        pay(player, def.cost);
        w.road[k] = kind;
      }
      break;
    }

    case CMD.WORKERS: {
      const b = ownedBuilding(cmd);
      if (!b || !b.complete || !b.def.workers) break;
      // `d` is a delta, `n` an absolute count; both are clamped in setWorkers
      const target = cmd.n !== undefined ? cmd.n : (b.workers || 0) + (cmd.d || 0);
      setWorkers(b, target);
      break;
    }

    // One button, two sources: the player pulls a grown resident off the
    // housing headroom by hand -- never spawned automatically by a tick, or
    // "created at the town centre" (see todo_worker_ai.md) would be a lie
    // the player never gets to see. Once that headroom is empty the same
    // button falls back to the old paid, timed training queue, exactly as
    // it did before this existed.
    case CMD.SPAWN_RESIDENT: {
      const b = ownedBuilding(cmd);
      if (!b || !b.complete || !b.def.trains || b.def.trains.indexOf('villager') < 0) break;
      if (spawnResident(player)) break;
      queueUnit(b, 'villager');
      break;
    }

    case CMD.RESIGN: {
      player.defeated = true;
      for (const b of G.buildings.slice()) if (!b.dead && b.owner === cmd.p) killEntity(b, null);
      for (const u of G.units.slice()) if (!u.dead && u.owner === cmd.p) killEntity(u, null);
      G.toast(`${player.name} hat aufgegeben`, true);
      break;
    }

    default:
      break;
  }
}

if (typeof module !== 'undefined') module.exports = { CMD, executeCommand };
