// ---------------------------------------------------------------------------
// entities_build.js - construction: finding a free build spot, keeping the
// site clear of standing units, and advancing a builder's work order.
// ---------------------------------------------------------------------------
'use strict';

function hasBuilding(owner, type) {
  for (const b of G.buildings) if (!b.dead && b.owner === owner && b.type === type && b.complete) return true;
  return false;
}

function findBuildSpot(owner, x, y, type, maxR) {
  const def = BUILDINGS[type];
  x = Math.floor(x); y = Math.floor(y);
  for (let r = 1; r <= (maxR || 10); r++) {
    const ring = U.ringTiles(x, y, 1, 1, r);
    // shuffle-ish scan so buildings don't line up in one direction
    for (let i = 0; i < ring.length; i++) {
      const t = ring[(i * 7) % ring.length];
      if (G.world.canPlace(t.x, t.y, def.w, def.h, def) && areaClearOfUnits(t.x, t.y, def.w, def.h)
          && siteOkAt(type, t.x, t.y)) {
        return { x: t.x, y: t.y };
      }
    }
  }
  return null;
}

function areaClearOfUnits(x, y, w, h) {
  nearbyUnits(x + w / 2, y + h / 2, Math.max(w, h) + 1, _scratch);
  for (const u of _scratch) {
    if (u.dead) continue;
    if (u.x >= x - 0.2 && u.x <= x + w + 0.2 && u.y >= y - 0.2 && u.y <= y + h + 0.2) return false;
  }
  return true;
}

// A site is not always clear when the tiles turn solid: the player clicks a
// spot and the crowd standing there does not step aside first, and the AI
// plans against a spatial hash that is one tick old. Anyone left inside the
// footprint would be sealed into a wall, so push them out the moment the
// building appears. Scans G.units rather than the hash -- this runs once per
// building, and it has to be right even when the hash is stale.
function evictUnitsFromArea(x, y, w, h) {
  for (const u of G.units) {
    if (u.dead) continue;
    if (u.x < x - 0.05 || u.x > x + w + 0.05) continue;
    if (u.y < y - 0.05 || u.y > y + h + 0.05) continue;
    teleportFree(u, u.x, u.y, 10);
  }
}

function updateBuildOrder(u, dt) {
  const b = getEntity(u.order.target, 'building');
  if (!b) { u.order = { type: 'idle' }; return; }
  if (b.complete) {
    if (u.order.thenFarm && b.def.farm) { orderGather(u, b); return; }
    // after building a dropoff, start gathering the matching resource
    autoTaskAfterBuild(u, b);
    return;
  }
  // Path towards the centre (a stable goal) but start work as soon as we are
  // beside the footprint. Measuring the reach from the centre left only ~0.9
  // tiles of slack on a small building, which is far less than the pathfinder
  // can reliably deliver in a crowded town -- builders then stood two tiles
  // away re-planning forever and the site never advanced.
  const reach = Math.max(b.w, b.h) / 2 + 0.9;
  const atSite = edgeDistance(u, b) <= 1.5;
  if (atSite || approach(u, b.cx, b.cy, reach, dt)) {
    u.path = null;
    u.facing = Math.atan2(b.cy - u.y, b.cx - u.x);
    u.anim += dt * 6;
    u.act = 'build';
    const speed = 1 / b.def.buildTime;
    // multiple builders speed it up with diminishing returns (approx. AoE rule)
    b.buildProgress = Math.min(1, b.buildProgress + speed * dt * 1.0);
    b.hp = Math.max(b.hp, Math.floor(b.maxHp * (0.05 + 0.95 * b.buildProgress)));
    b.smoke = 0.3;
    if (b.buildProgress >= 1) {
      b.complete = true;
      b.hp = b.maxHp;
      G.players[b.owner].stats.built++;
      recomputePop(G.players[b.owner]);
      autoStaff(b);
      if (b.owner === G.humanId) G.toast(`${b.def.name} fertiggestellt`);
      if (u.order.thenFarm && b.def.farm) { orderGather(u, b); return; }
      autoTaskAfterBuild(u, b);
    }
  }
}

function autoTaskAfterBuild(u, b) {
  const dl = b.def.dropoff;
  if (b.def.farm) { orderGather(u, b); return; }
  if (dl && dl.length) {
    const res = dl.length === 1 ? dl[0] : 'gold';
    const n = findNearestNode(b.cx, b.cy, res, 12);
    if (n) { orderGather(u, n); return; }
  }
  u.order = { type: 'idle' };
}
