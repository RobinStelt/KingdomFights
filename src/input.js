// ---------------------------------------------------------------------------
// input.js - mouse, keyboard, selection, order issuing
// ---------------------------------------------------------------------------
'use strict';

const Input = {
  keys: {},
  panSpeed: 900,
  edgeScroll: true,
  mouseX: 0, mouseY: 0,
  mouseInCanvas: false,
  down: false,
  dragStart: null,
  moved: false,
  lastClickT: 0, lastClickId: null,
  groups: {},
};

// Mouse events arrive in CSS pixels, but the projection works in canvas pixels.
// Whenever the two differ (window resize, zoomed page, HiDPI) an unscaled click
// lands several tiles away from where the player aimed.
function canvasPos(e) {
  const cv = G.canvas;
  const r = cv.getBoundingClientRect();
  return {
    x: (e.clientX - r.left) * (cv.width / (r.width || 1)),
    y: (e.clientY - r.top) * (cv.height / (r.height || 1)),
  };
}

function selKey(e) {
  return (e.kind === 'building' ? 'b' : e.kind === 'node' ? 'n' : 'u') + e.id;
}
function fromSelKey(k) {
  const id = parseInt(k.slice(1), 10);
  if (k[0] === 'b') { const b = G.buildingById.get(id); return b && !b.dead ? b : null; }
  if (k[0] === 'n') { const n = G.nodes[id]; return n && !n.dead ? n : null; }
  const u = G.unitById.get(id); return u && !u.dead && !u.garrisoned ? u : null;
}
function selectedEntities() {
  const out = [];
  for (const k of G.selection) { const e = fromSelKey(k); if (e) out.push(e); }
  return out;
}
function selectedOwnUnits() {
  return selectedEntities().filter((e) => e.kind === 'unit' && e.owner === G.humanId);
}

function clearSelection() {
  G.selection.clear();
  UI.cardMode = null;      // leaving a selection also leaves the build submenu
  G.dirtySelection = true;
}
function addToSelection(e) { G.selection.add(selKey(e)); G.dirtySelection = true; }

// ---------------------------------------------------------------------------
function unitAtScreen(sx, sy) {
  const w = toWorld(sx, sy);
  let best = null, bd = 17 * Cam.zoom;
  for (const u of G.units) {
    if (u.dead) continue;
    if (u.owner !== G.humanId && !G.revealAll && !G.viewFog.isVisible(Math.floor(u.x), Math.floor(u.y))) continue;
    const p = toScreen(u.x, u.y);
    const dx = p.x - sx;
    const dy = (p.y - 11 * Cam.zoom) - sy;   // click box sits over the sprite body
    const d = Math.hypot(dx, dy * 0.8);
    if (d < bd) { bd = d; best = u; }
  }
  if (best) return best;
  const tx = Math.floor(w.x), ty = Math.floor(w.y);
  if (G.world.inBounds(tx, ty)) {
    if (G.revealAll || G.viewFog.isExplored(tx, ty)) {
      const bid = G.world.buildingAt[G.world.i(tx, ty)];
      if (bid >= 0) { const b = G.buildingById.get(bid); if (b && !b.dead) return b; }
    }
    const nid = G.world.nodeAt[G.world.i(tx, ty)];
    if (nid >= 0) { const n = G.nodes[nid]; if (n && !n.dead) return n; }
    // animals do not block tiles, look for one nearby
    for (const n of G.nodes) {
      if (n.dead) continue;
      if (!isAnimalNode(n.type)) continue;
      if (Math.abs(n.x - tx) <= 1 && Math.abs(n.y - ty) <= 1) return n;
    }
  }
  return null;
}

function boxSelect(x0, y0, x1, y1, additive) {
  const lx = Math.min(x0, x1), rx = Math.max(x0, x1);
  const ty = Math.min(y0, y1), by = Math.max(y0, y1);
  if (!additive) clearSelection();
  const found = [];
  for (const u of G.units) {
    if (u.dead || u.owner !== G.humanId) continue;
    const p = toScreen(u.x, u.y);
    if (p.x >= lx && p.x <= rx && p.y >= ty - 14 && p.y <= by + 6) found.push(u);
  }
  // prefer military over villagers when both are boxed
  const military = found.filter((u) => u.type !== 'villager');
  const list = military.length ? military : found;
  for (const u of list) addToSelection(u);
  if (!list.length && !additive) {
    // fall back to a single building inside the box
    for (const b of G.buildings) {
      if (b.dead || b.owner !== G.humanId) continue;
      const p = toScreen(b.cx, b.cy);
      if (p.x >= lx && p.x <= rx && p.y >= ty && p.y <= by) { addToSelection(b); break; }
    }
  }
}

function selectSameTypeOnScreen(type) {
  clearSelection();
  for (const u of G.units) {
    if (u.dead || u.owner !== G.humanId || u.type !== type) continue;
    const p = toScreen(u.x, u.y);
    if (p.x >= 0 && p.x <= G.canvas.width && p.y >= 0 && p.y <= G.canvas.height) addToSelection(u);
  }
}

// ---------------------------------------------------------------------------
// Orders
// ---------------------------------------------------------------------------
// Every function below only *describes* what the player wants; the simulation
// applies it later, when the turn carrying the command comes up. That delay is
// why the click marker is drawn immediately -- it is local feedback, not state.
function selectedUnitIds() {
  return selectedOwnUnits().map((u) => u.id);
}
function selectedOwnBuildings() {
  return selectedEntities().filter((e) => e.kind === 'building' && e.owner === G.humanId);
}

function issueOrderAt(sx, sy, additive) {
  const w = toWorld(sx, sy);
  const target = unitAtScreen(sx, sy);
  const ids = selectedUnitIds();

  // rally point for selected production buildings
  const rallyIds = selectedOwnBuildings().filter((b) => b.def.trains).map((b) => b.id);
  if (rallyIds.length) {
    const cmd = { c: CMD.RALLY, bs: rallyIds, x: w.x, y: w.y };
    if (target && target.kind === 'node') {
      cmd.k = 'n'; cmd.rid = target.id; cmd.res = target.res;
    } else if (target && target.kind === 'building' && target.owner === G.humanId) {
      cmd.k = 'b'; cmd.rid = target.id;
    }
    submitCommand(cmd);
    G.toast(cmd.k === 'n'
      ? `Sammelpunkt: neue Dorfbewohner sammeln ${RESOURCES[target.res].name}`
      : cmd.k === 'b'
        ? `Sammelpunkt: neue Einheiten gehen zum ${target.def.name}`
        : 'Sammelpunkt gesetzt');
  }

  if (!ids.length) return;

  const hostile = !!(target && target.kind !== 'node' && target.owner !== G.humanId);
  G.clickMarker = { x: w.x, y: w.y, t: 0.5, hostile };

  if (target && target.kind === 'node') {
    submitCommand({ c: CMD.GATHER, u: ids, n: target.id });
  } else if (target && target.kind !== 'node' && target.owner !== G.GAIA) {
    submitCommand({ c: CMD.TARGET, u: ids, t: target.id, k: target.kind });
  } else {
    submitCommand({ c: CMD.MOVE, u: ids, x: w.x, y: w.y });
  }
}

function formationMove(units, tx, ty) {
  const ids = units.map((u) => u.id);
  if (ids.length) submitCommand({ c: CMD.MOVE, u: ids, x: tx, y: ty });
}

function issueAttackMove(sx, sy) {
  const ids = selectedOwnUnits().filter((u) => u.def.atk > 0).map((u) => u.id);
  const w = toWorld(sx, sy);
  if (!ids.length) return;
  submitCommand({ c: CMD.ATTACK_MOVE, u: ids, x: w.x, y: w.y });
  G.clickMarker = { x: w.x, y: w.y, t: 0.6, hostile: true };
}

// ---------------------------------------------------------------------------
// Placement mode
// ---------------------------------------------------------------------------
function startPlacing(type) {
  const p = G.players[G.humanId];
  const def = BUILDINGS[type];
  if (def.age > p.age) { G.toast(`Benötigt ${AGES[def.age].name}`); return; }
  if (!canAfford(p, def.cost)) { G.toast('Nicht genug Rohstoffe'); return; }
  if (type === 'farm' && !hasBuilding(G.humanId, 'mill')) { G.toast('Benötigt eine Mühle'); return; }
  G.placing = { type };
}

function confirmPlacement() {
  if (!G.placing || !G.placeValid || !G.placeTile) return false;
  const p = G.players[G.humanId];
  const type = G.placing.type;
  const def = BUILDINGS[type];
  if (!canAfford(p, def.cost)) { G.toast('Nicht genug Rohstoffe'); G.placing = null; return false; }
  const vills = selectedOwnUnits().filter((u) => u.type === 'villager');
  if (!vills.length) { G.toast('Wähle zuerst einen Dorfbewohner'); return false; }
  submitCommand({
    c: CMD.BUILD, u: vills.map((v) => v.id),
    t: type, x: G.placeTile.x, y: G.placeTile.y,
  });
  if (!Input.keys.Shift) G.placing = null;
  return true;
}

// ---------------------------------------------------------------------------
// Camera helpers
// ---------------------------------------------------------------------------
function centerOn(x, y) { Cam.wx = x; Cam.wy = y; clampCam(); }
function clampCam() {
  Cam.wx = U.clamp(Cam.wx, 0, G.world.w);
  Cam.wy = U.clamp(Cam.wy, 0, G.world.h);
}

function focusSelection() {
  const es = selectedEntities();
  if (!es.length) return;
  let x = 0, y = 0;
  for (const e of es) { const c = entityCenter(e); x += c.x; y += c.y; }
  centerOn(x / es.length, y / es.length);
}

function findIdleVillager() {
  const list = G.units.filter((u) => !u.dead && u.owner === G.humanId && u.type === 'villager' && u.order.type === 'idle');
  if (!list.length) { G.toast('Keine untätigen Dorfbewohner'); return; }
  G.idleIdx = (G.idleIdx || 0) % list.length;
  const u = list[G.idleIdx++];
  clearSelection(); addToSelection(u); centerOn(u.x, u.y);
}

function selectTownCenter() {
  const tcs = G.buildings.filter((b) => !b.dead && b.owner === G.humanId && b.type === 'towncenter');
  if (!tcs.length) return;
  G.tcIdx = (G.tcIdx || 0) % tcs.length;
  const b = tcs[G.tcIdx++];
  clearSelection(); addToSelection(b); centerOn(b.cx, b.cy);
}

function selectAllMilitary() {
  clearSelection();
  for (const u of G.units) {
    if (!u.dead && u.owner === G.humanId && u.type !== 'villager') addToSelection(u);
  }
}

// ---------------------------------------------------------------------------
function bindInput() {
  const cv = G.canvas;

  cv.addEventListener('contextmenu', (e) => e.preventDefault());

  cv.addEventListener('mousedown', (e) => {
    const { x, y } = canvasPos(e);
    if (e.button === 0) {
      if (G.placing && G.placing.road) {
        const w = toWorld(x, y);
        G.roadDrag = { x0: Math.floor(w.x), y0: Math.floor(w.y) };
        return;
      }
      if (G.placing) { confirmPlacement(); return; }
      if (G.attackMoveArmed) { G.attackMoveArmed = false; issueAttackMove(x, y); return; }
      Input.down = true;
      Input.moved = false;
      Input.dragStart = { x, y };
      G.dragSelect = { x0: x, y0: y, x1: x, y1: y };
    } else if (e.button === 2) {
      if (G.placing) { G.placing = null; G.roadDrag = null; return; }
      issueOrderAt(x, y, e.shiftKey);
    } else if (e.button === 1) {
      Input.panning = { x, y, cx: Cam.wx, cy: Cam.wy };
      e.preventDefault();
    }
  });

  window.addEventListener('mousemove', (e) => {
    const { x, y } = canvasPos(e);
    Input.mouseX = x; Input.mouseY = y;
    Input.mouseInCanvas = x >= 0 && y >= 0 && x < cv.width && y < cv.height;
    if (Input.mouseInCanvas) G.hoverTile = toWorld(x, y);
    if (Input.down && G.dragSelect) {
      G.dragSelect.x1 = x; G.dragSelect.y1 = y;
      if (Math.abs(x - Input.dragStart.x) > 4 || Math.abs(y - Input.dragStart.y) > 4) Input.moved = true;
    }
    if (Input.panning) {
      const dx = (x - Input.panning.x) / Cam.zoom;
      const dy = (y - Input.panning.y) / Cam.zoom;
      const w = U.isoToWorld(-dx, -dy);
      Cam.wx = Input.panning.cx + w.x;
      Cam.wy = Input.panning.cy + w.y;
      clampCam();
    }
  });

  window.addEventListener('mouseup', (e) => {
    if (e.button === 1) { Input.panning = null; return; }
    if (e.button === 0 && G.roadDrag && G.placing && G.placing.road) {
      const r0 = cv.getBoundingClientRect();
      const wp = toWorld((e.clientX - r0.left) * (cv.width / (r0.width || 1)),
                         (e.clientY - r0.top) * (cv.height / (r0.height || 1)));
      submitCommand({ c: CMD.ROAD, t: G.placing.type,
        x0: G.roadDrag.x0, y0: G.roadDrag.y0,
        x1: Math.floor(wp.x), y1: Math.floor(wp.y) });
      G.roadDrag = null;
      if (!Input.keys.Shift) G.placing = null;
      return;
    }
    if (e.button !== 0) return;
    if (!Input.down) return;
    Input.down = false;
    const { x, y } = canvasPos(e);
    const s = G.dragSelect;
    G.dragSelect = null;
    if (!s) return;
    if (Input.moved) {
      boxSelect(s.x0, s.y0, x, y, e.shiftKey);
    } else {
      const t = unitAtScreen(x, y);
      const now = performance.now();
      if (!t) { if (!e.shiftKey) clearSelection(); return; }
      if (t.kind === 'unit' && t.owner === G.humanId &&
          now - Input.lastClickT < 350 && Input.lastClickId === t.id) {
        selectSameTypeOnScreen(t.type);
      } else if (e.ctrlKey && t.kind === 'unit' && t.owner === G.humanId) {
        selectSameTypeOnScreen(t.type);
      } else if (e.shiftKey) {
        const k = selKey(t);
        if (G.selection.has(k)) { G.selection.delete(k); G.dirtySelection = true; }
        else addToSelection(t);
      } else {
        clearSelection(); addToSelection(t);
      }
      Input.lastClickT = now; Input.lastClickId = t.id;
    }
  });

  cv.addEventListener('wheel', (e) => {
    e.preventDefault();
    const before = toWorld(Input.mouseX, Input.mouseY);
    Cam.zoom = U.clamp(Cam.zoom * (e.deltaY < 0 ? 1.12 : 1 / 1.12), Cam.minZoom, Cam.maxZoom);
    const after = toWorld(Input.mouseX, Input.mouseY);
    Cam.wx += before.x - after.x;
    Cam.wy += before.y - after.y;
    clampCam();
  }, { passive: false });

  // ---- minimap ----
  const mm = G.minimap;
  const mmJump = (e) => {
    const r = mm.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width * G.world.w;
    const y = (e.clientY - r.top) / r.height * G.world.h;
    if (e.buttons === 2 || e.button === 2) {
      const units = selectedOwnUnits();
      if (units.length) formationMove(units, x, y);
    } else centerOn(x, y);
  };
  mm.addEventListener('mousedown', (e) => { e.preventDefault(); mm.dragging = e.button === 0; mmJump(e); });
  mm.addEventListener('mousemove', (e) => { if (mm.dragging) mmJump(e); });
  window.addEventListener('mouseup', () => { mm.dragging = false; });
  mm.addEventListener('contextmenu', (e) => e.preventDefault());

  // ---- keyboard ----
  window.addEventListener('keydown', (e) => {
    if (e.target && (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA')) return;
    Input.keys[e.key] = true;
    Input.keys[e.code] = true;

    // Escape peels one layer off at a time -- placement, then whatever window
    // is open, then the selection -- and only opens the menu once there is
    // nothing left to back out of.
    if (e.key === 'Escape') {
      if (document.getElementById('startModal').style.display !== 'none') return;
      if (G.placing) { G.placing = null; }
      else if (Stats.open) closeStatsPanel();
      else if (GameMenu.open) closeGameMenu();
      else if (document.getElementById('saveModal').style.display !== 'none') closeSaveDialog();
      else if (UI.cardMode) closeMenus();
      else if (G.selection.size) clearSelection();
      else openGameMenu();
      return;
    }
    if (e.key === 'F2') { e.preventDefault(); toggleStatsPanel(); return; }
    if (e.code === 'Space') { focusSelection(); e.preventDefault(); return; }

    // control groups
    if (/^[0-9]$/.test(e.key)) {
      const g = e.key;
      if (e.ctrlKey) {
        Input.groups[g] = Array.from(G.selection);
        G.toast(`Gruppe ${g} gespeichert`);
      } else {
        const grp = Input.groups[g];
        if (grp && grp.length) {
          clearSelection();
          for (const k of grp) { const en = fromSelKey(k); if (en) G.selection.add(k); }
          G.dirtySelection = true;
          if (G.lastGroupKey === g && performance.now() - (G.lastGroupT || 0) < 400) focusSelection();
          G.lastGroupKey = g; G.lastGroupT = performance.now();
        }
      }
      e.preventDefault();
      return;
    }

    const k = e.key.toLowerCase();
    // Quick save/load. Both keys mean something to the browser, so the default
    // has to go before the game reacts.
    if (e.ctrlKey && k === 's') { e.preventDefault(); quickSave(); return; }
    if (e.ctrlKey && k === 'l') { e.preventDefault(); quickLoad(); return; }
    if (k === 'h') { selectTownCenter(); return; }
    if (k === 'l') { toggleStorePanel(); return; }
    if (k === 't' && !e.ctrlKey && !selectedOwnUnits().length) { toggleTreePanel(); return; }
    if (k === '.' || k === ',') { findIdleVillager(); return; }
    if (k === 'a' && !e.ctrlKey && selectedOwnUnits().length) { G.attackMoveArmed = true; G.toast('Angriffsbefehl: Ziel anklicken'); return; }
    if (k === 'g') { const u = selectedOwnUnits(); if (u.length) selectAllMilitary(); else selectAllMilitary(); return; }
    if (k === 'delete') {
      const ids = selectedUnitIds();
      const b = selectedOwnBuildings()[0];
      if (ids.length || b) submitCommand({ c: CMD.DELETE, u: ids, b: b ? b.id : undefined });
      clearSelection();
      return;
    }
    if (k === 's') {
      const ids = selectedUnitIds();
      if (ids.length) submitCommand({ c: CMD.STOP, u: ids });
      return;
    }
    if (k === 'f' && e.shiftKey) { G.revealAll = !G.revealAll; G.toast(G.revealAll ? 'Karte aufgedeckt' : 'Nebel aktiv'); return; }
    if (k === 'p') { G.paused = !G.paused; G.toast(G.paused ? 'Pause' : 'Weiter'); return; }
    // command-card hotkeys 'q','w','e','r','t','y','u','i' etc. are handled by UI
    if (G.onHotkey) G.onHotkey(k, e);
  });

  window.addEventListener('keyup', (e) => {
    Input.keys[e.key] = false;
    Input.keys[e.code] = false;
  });

  window.addEventListener('blur', () => { Input.keys = {}; Input.down = false; G.dragSelect = null; });
}

// per-frame camera scrolling
function updateCamera(dt) {
  let dx = 0, dy = 0;
  const k = Input.keys;
  if (k.ArrowLeft || k.KeyA && false) dx -= 1;
  if (k.ArrowRight) dx += 1;
  if (k.ArrowUp) dy -= 1;
  if (k.ArrowDown) dy += 1;

  if (Input.edgeScroll && Input.mouseInCanvas && !Input.panning) {
    const m = 18;
    if (Input.mouseX < m) dx -= 1;
    if (Input.mouseX > G.canvas.width - m) dx += 1;
    if (Input.mouseY < m) dy -= 1;
    if (Input.mouseY > G.canvas.height - m) dy += 1;
  }
  if (dx || dy) {
    const sp = (Input.panSpeed / Cam.zoom) * dt;
    const w = U.isoToWorld(dx * sp, dy * sp);
    Cam.wx += w.x; Cam.wy += w.y;
    clampCam();
  }
}
