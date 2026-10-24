// ---------------------------------------------------------------------------
// render_scene_buildings.js - drawing one building into the scene: the
// rendered sprite where one exists, the procedural shape from
// render_build.js otherwise, plus crew pips and health/build-progress bars.
// ---------------------------------------------------------------------------
'use strict';

// Only what the still render cannot carry: smoke, steam and a glint. Sails,
// kilns, anvils and crops are modelled in 3D, and drawing the canvas version
// on top of them produced a giant white cross over the mill.
const LIVE_PROPS = ['smoke', 'steam', 'goldGlint'];

// Animated layers whose frames show a person actually doing the job (the
// miller hauling sacks, the smith at the anvil, ...) rather than a machine
// running on its own (sails in the wind, a bell, a portcullis). Named by the
// same layer names tools/blender_buildings.py's ANIM dict renders them under,
// which is why the list stays flat instead of per building. When a workshop
// has no one staffing it, these freeze on `drawBuildingSprite` -- an unstaffed
// mill still creaks in the wind, but no miller is there to haul sacks.
const PERSON_LAYERS = new Set([
  'miller', 'clerk', 'smith', 'sawyer', 'cutter', 'herbal', 'butcher',
  'mender', 'reaper', 'baker', 'trader', 'collier', 'digger', 'potter',
  'moulder', 'smelter', 'tanner', 'shepherd', 'visitor', 'grinder',
  'archer', 'drill',
]);

// A building going up is a different object from the building, not the same
// object with its top cut off, so it gets its own sprite: the site, with the
// stages of the build as layers over it. Which stages are drawn comes from
// build progress, which is why three renders cover the whole build.
function drawConstructionSite(ctx, b, g) {
  const key = b.type + '_site';
  const info = Sprites.manifest && Sprites.manifest[key];
  const img = info && buildingImage(key);
  if (!info || !img || !img.complete || !img.naturalWidth) return false;
  const z = g.z;
  const w = info.sw * z, h = info.sh * z;
  const x = g.cx - info.ax * z;
  const y = g.cy - info.ay * z;
  ctx.drawImage(img, x, y, w, h);
  for (const st of info.stages || []) {
    if (b.buildProgress < st.at) continue;
    const s = buildingImage(key, st.name);
    if (s && s.complete && s.naturalWidth) ctx.drawImage(s, x, y, w, h);
  }
  for (const layer of info.anim || []) {        // the builders working on it
    const f = animFrame(b, layer, key);
    if (f) ctx.drawImage(f, x, y, w, h);
  }
  return true;
}

// The sprite is drawn so its recorded anchor sits on the footprint centre.
function drawBuildingSprite(ctx, b, g) {
  if (!b.complete && drawConstructionSite(ctx, b, g)) return true;
  const info = Sprites.manifest && Sprites.manifest[b.type];
  const img = info && buildingImage(b.type);
  if (!info || !img || !img.complete || !img.naturalWidth) return false;
  const z = g.z;
  const w = info.sw * z, h = info.sh * z;
  const x = g.cx - info.ax * z;
  const y = g.cy - info.ay * z;

  if (!b.complete) {
    // no site rendered for this building yet: the old stand-in, which shows
    // the lower part of the finished sprite growing out of the ground
    const grow = Math.max(0.12, b.buildProgress);
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y + h * (1 - grow), w, h * grow);
    ctx.clip();
    ctx.globalAlpha = 0.85;
    ctx.drawImage(img, x, y, w, h);
    ctx.restore();
    ctx.globalAlpha = 1;
  } else {
    ctx.drawImage(img, x, y, w, h);
    // sails turning, a miller hauling sacks -- only on a finished building
    const unstaffed = !!b.def.workers && !b.workers;
    for (const layer of info.anim || []) {
      if (unstaffed && PERSON_LAYERS.has(layer.name)) continue;   // no one home
      const f = animFrame(b, layer);
      if (f) ctx.drawImage(f, x, y, w, h);
    }
  }
  return true;
}

function drawBuilding(ctx, b) {
  const g = buildingGeom(b);
  const look = lookFor(b.type);
  const color = G.players[b.owner].color;
  const prog = b.complete ? 1 : Math.max(0.12, b.buildProgress);
  const z = g.z;

  // ground footprint, tinted by the owner
  ctx.beginPath();
  ctx.moveTo(g.top.x, g.top.y); ctx.lineTo(g.right.x, g.right.y);
  ctx.lineTo(g.bottom.x, g.bottom.y); ctx.lineTo(g.left.x, g.left.y);
  ctx.closePath();
  const spriteImg = Sprites.manifest && Sprites.manifest[b.type] && buildingImage(b.type);
  const hasSprite = !!(spriteImg && spriteImg.naturalWidth);
  if (!hasSprite || !b.complete) {
    ctx.fillStyle = b.complete ? 'rgba(58,46,30,0.45)' : 'rgba(120,100,60,0.5)';
    ctx.fill();
  }
  ctx.strokeStyle = color;              // ownership stays a canvas overlay
  ctx.lineWidth = 1.5;
  ctx.stroke();

  // 3D sprite when we have one, procedural shapes otherwise
  const usedSprite = drawBuildingSprite(ctx, b, g);
  const apex = usedSprite
    ? { x: g.cx, y: g.cy - (Sprites.manifest[b.type].apex || 0) * z }
    : drawShape(ctx, b, g, look, prog, color);

  // Props only appear once the building stands: a half-built bakery has no
  // oven yet, which also makes construction progress readable at a glance.
  if (b.complete) {
    // With a sprite the static detail is already in the picture; only the
    // living parts stay on canvas -- smoke, turning sails, a beating hammer.
    const live = usedSprite ? LIVE_PROPS : null;
    for (const name of look.props) {
      if (live && live.indexOf(name) < 0) continue;
      const fn = PROPS[name];
      if (fn) fn(ctx, g, apex, z, color, b);
    }
    // a coloured pennant marks ownership on anything without its own banner
    if (look.props.indexOf('banner') < 0 && look.shape !== 'field' && look.shape !== 'wall') {
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(g.cx, apex.y - 3 * z, 2.6 * z, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = 'rgba(0,0,0,0.35)';
      ctx.lineWidth = 1;
      ctx.stroke();
    }
  } else if (!usedSprite) {
    ctx.strokeStyle = 'rgba(90,70,40,0.9)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(g.left.x, g.left.y - look.h * z * prog);
    ctx.lineTo(g.right.x, g.right.y - look.h * z * prog);
    ctx.moveTo(g.top.x, g.top.y - look.h * z * prog);
    ctx.lineTo(g.bottom.x, g.bottom.y - look.h * z * prog);
    ctx.stroke();
  }

  // Crew pips: one small box per worker slot, filled when it is manned. You
  // can see at a glance which workshops are running short-handed without
  // clicking a single one.
  if (b.complete && b.def.workers && Cam.zoom > 0.6) {
    const n = b.def.workers, have = b.workers || 0;
    const bw = 5 * z, gap = 1.6 * z;
    const total = n * bw + (n - 1) * gap;
    const sx = g.cx - total / 2, sy = apex.y - 22 * z;
    for (let i = 0; i < n; i++) {
      const x = sx + i * (bw + gap);
      ctx.fillStyle = i < have ? '#7fa8e0' : 'rgba(20,16,12,0.55)';
      ctx.fillRect(x, sy, bw, 7 * z);
      ctx.strokeStyle = 'rgba(0,0,0,0.55)';
      ctx.lineWidth = 1;
      ctx.strokeRect(x, sy, bw, 7 * z);
    }
  }

  // status pip: a red dot means this workshop has stopped
  if (b.complete && b.status && b.status !== 'ok' && Cam.zoom > 0.55) {
    ctx.fillStyle = '#e05555';
    ctx.beginPath();
    ctx.arc(g.cx + 12 * z, apex.y - 10 * z, 3.2 * z, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = 'rgba(0,0,0,0.5)'; ctx.lineWidth = 1; ctx.stroke();
  }

  if (b.hp < b.maxHp || !b.complete) {
    const w = 40 * z;
    drawBar(ctx, g.cx - w / 2, apex.y - 16 * z, w, 5 * z,
      b.complete ? b.hp / b.maxHp : b.buildProgress,
      b.complete ? '#3fbf4f' : '#e8c14a');
  }
}
