// ---------------------------------------------------------------------------
// render_units.js - ships, horses, tools and the vector fallback figure used
// for villagers and soldiers whenever a rendered sprite sheet is missing.
// ---------------------------------------------------------------------------
'use strict';

// Ships: hull, mast and sail, scaled by how big the vessel is. The sail carries
// the player colour, which is what you actually pick out at a distance.
function drawShip(ctx, u, p, s, color) {
  const big = u.def.pop >= 3 ? 1.35 : u.def.pop >= 2 ? 1.15 : 0.9;
  const L = 15 * s * big, Hh = 5 * s * big;
  const roll = Math.sin(G.time * 1.3 + u.id) * 0.9 * s;
  const dir = Math.cos(u.facing) >= 0 ? 1 : -1;
  const y = p.y - 2 * s + roll;

  // wake
  ctx.fillStyle = 'rgba(210,235,250,0.22)';
  ctx.beginPath();
  ctx.ellipse(p.x - dir * L * 0.7, y + 2 * s, L * 0.8, Hh * 0.7, 0, 0, Math.PI * 2);
  ctx.fill();

  // hull
  ctx.fillStyle = '#6b4a2c';
  ctx.beginPath();
  ctx.moveTo(p.x - L, y);
  ctx.quadraticCurveTo(p.x, y + Hh * 1.6, p.x + L, y);
  ctx.lineTo(p.x + L * 0.8, y - Hh * 0.7);
  ctx.lineTo(p.x - L * 0.8, y - Hh * 0.7);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = '#4e351e';
  ctx.beginPath();
  ctx.moveTo(p.x - L * 0.8, y - Hh * 0.7);
  ctx.lineTo(p.x + L * 0.8, y - Hh * 0.7);
  ctx.lineTo(p.x + L * 0.8, y - Hh * 0.2);
  ctx.lineTo(p.x - L * 0.8, y - Hh * 0.2);
  ctx.closePath();
  ctx.fill();

  // mast and sail
  const mastH = 22 * s * big;
  ctx.strokeStyle = '#5a3f26';
  ctx.lineWidth = 1.8 * s;
  ctx.beginPath();
  ctx.moveTo(p.x, y - Hh * 0.6);
  ctx.lineTo(p.x, y - Hh - mastH);
  ctx.stroke();

  if (u.def.sails !== false) {
    ctx.fillStyle = '#e8e2d2';
    ctx.beginPath();
    ctx.moveTo(p.x - 1 * s, y - Hh - mastH * 0.95);
    ctx.quadraticCurveTo(p.x + dir * 12 * s * big, y - Hh - mastH * 0.5,
                         p.x - 1 * s, y - Hh - mastH * 0.12);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(p.x - 1 * s, y - Hh - mastH * 0.95);
    ctx.quadraticCurveTo(p.x + dir * 8 * s * big, y - Hh - mastH * 0.72,
                         p.x - 1 * s, y - Hh - mastH * 0.55);
    ctx.closePath();
    ctx.fill();
  }
  // pennant
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(p.x, y - Hh - mastH);
  ctx.lineTo(p.x + dir * 8 * s, y - Hh - mastH + 2.5 * s);
  ctx.lineTo(p.x, y - Hh - mastH + 5 * s);
  ctx.closePath();
  ctx.fill();

  if (u.hp < u.maxHp) drawBar(ctx, p.x - 13 * s, p.y - 34 * s, 26 * s, 3.5 * s, u.hp / u.maxHp, '#3fbf4f');
  if (G.selection.has('u' + u.id)) {
    ctx.strokeStyle = '#e8f5c8';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, L * 1.1, Hh * 1.4, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
}

// ---------------------------------------------------------------------------
// Horses.
//
// Drawn as an actual animal rather than a blob: barrel chest, arched neck,
// wedge head with muzzle and ears, mane and tail, and four legs on a two-beat
// gait. Coat colour is picked from the unit id so a group of cavalry does not
// look cloned, and the saddle blanket carries the player colour.
// ---------------------------------------------------------------------------
const HORSE_COATS = [
  { body: '#6f4a2a', shade: '#57381f', hair: '#2e2015' },   // bay
  { body: '#8a5a30', shade: '#6d4423', hair: '#3d2a17' },   // chestnut
  { body: '#3a3330', shade: '#2a2422', hair: '#191413' },   // black
  { body: '#9b968e', shade: '#7e7972', hair: '#5b5751' },   // grey
  { body: '#c9a877', shade: '#a98a5e', hair: '#4a3a24' },   // dun
];

function drawHorse(ctx, p, s, dir, u, playerColor) {
  const coat = HORSE_COATS[u.id % HORSE_COATS.length];
  const moving = !!u.path;
  // legs swing while walking, breathe gently while standing
  const gait = moving ? u.anim * 1.15 : G.time * 1.6 + u.id;
  const swing = moving ? Math.sin(gait) : Math.sin(gait) * 0.12;
  const swing2 = moving ? Math.sin(gait + Math.PI) : Math.sin(gait + Math.PI) * 0.12;
  const lift = moving ? Math.abs(Math.sin(gait * 2)) * 1.2 * s : 0;

  const bx = p.x, by = p.y - 11 * s - lift * 0.4;     // barrel centre
  const F = dir;                                       // +1 faces right

  // --- shadow -------------------------------------------------------------
  ctx.fillStyle = 'rgba(0,0,0,0.26)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1 * s, 13 * s, 4.6 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  // --- far legs (drawn first so they sit behind the barrel) ---------------
  const leg = (ox, oy, ang, len, col) => {
    ctx.strokeStyle = col;
    ctx.lineWidth = 2.5 * s;
    ctx.lineCap = 'round';
    const kx = bx + ox * F, ky = by + oy;
    const mx = kx + Math.sin(ang) * len * 0.5 * s * F;
    const my = ky + Math.cos(ang * 0.5) * len * 0.5 * s;
    const ex = mx + Math.sin(ang * 0.6) * len * 0.5 * s * F;
    const ey = p.y - 0.5 * s;
    ctx.beginPath();
    ctx.moveTo(kx, ky);
    ctx.quadraticCurveTo(mx, my, ex, ey);
    ctx.stroke();
    ctx.lineCap = 'butt';
    return { x: ex, y: ey };
  };

  const hoofFar = coat.shade;
  leg(6.5 * 1, 2.5 * s, swing2 * 0.5, 11, hoofFar);      // far fore
  leg(-6.5 * 1, 2.5 * s, swing * 0.5, 11, hoofFar);      // far hind

  // --- tail ---------------------------------------------------------------
  ctx.strokeStyle = coat.hair;
  ctx.lineWidth = 3 * s;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(bx - 9 * s * F, by - 1 * s);
  ctx.quadraticCurveTo(
    bx - 13 * s * F, by + 2 * s + swing * 0.8 * s,
    bx - 12 * s * F, by + 8 * s);
  ctx.stroke();
  ctx.lineCap = 'butt';

  // --- barrel -------------------------------------------------------------
  ctx.fillStyle = coat.body;
  ctx.beginPath();
  ctx.ellipse(bx, by, 10.5 * s, 5.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // hindquarters
  ctx.beginPath();
  ctx.ellipse(bx - 7 * s * F, by - 0.6 * s, 5.2 * s, 5.2 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // belly shading
  ctx.fillStyle = coat.shade;
  ctx.beginPath();
  ctx.ellipse(bx, by + 2.4 * s, 9 * s, 2.6 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  // --- neck and head ------------------------------------------------------
  const nx = bx + 7.5 * s * F, ny = by - 2.5 * s;       // neck base
  const hx = bx + 13.5 * s * F, hy = by - 10 * s;       // poll (top of head)
  ctx.fillStyle = coat.body;
  ctx.beginPath();
  ctx.moveTo(nx - 2.5 * s * F, ny + 3 * s);
  ctx.quadraticCurveTo(nx + 3 * s * F, ny - 4 * s, hx - 0.5 * s * F, hy + 1 * s);
  ctx.lineTo(hx + 2.5 * s * F, hy + 3.5 * s);
  ctx.quadraticCurveTo(nx + 4 * s * F, ny + 1 * s, nx + 1 * s * F, ny + 4 * s);
  ctx.closePath();
  ctx.fill();

  // head: wedge from poll down to the muzzle
  ctx.beginPath();
  ctx.moveTo(hx - 1.5 * s * F, hy - 0.5 * s);
  ctx.lineTo(hx + 3.5 * s * F, hy + 0.5 * s);
  ctx.lineTo(hx + 5.2 * s * F, hy + 4.6 * s);
  ctx.lineTo(hx + 2.2 * s * F, hy + 5.4 * s);
  ctx.lineTo(hx - 1.2 * s * F, hy + 3 * s);
  ctx.closePath();
  ctx.fill();
  // muzzle
  ctx.fillStyle = coat.shade;
  ctx.beginPath();
  ctx.ellipse(hx + 4.2 * s * F, hy + 4.6 * s, 1.8 * s, 1.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();
  // eye
  ctx.fillStyle = '#15100c';
  ctx.beginPath();
  ctx.arc(hx + 1.6 * s * F, hy + 1.9 * s, 0.7 * s, 0, Math.PI * 2);
  ctx.fill();
  // ears
  ctx.fillStyle = coat.body;
  for (let i = 0; i < 2; i++) {
    const ex2 = hx + (-0.6 + i * 1.7) * s * F;
    ctx.beginPath();
    ctx.moveTo(ex2, hy);
    ctx.lineTo(ex2 + 0.9 * s * F, hy - 2.6 * s);
    ctx.lineTo(ex2 + 1.7 * s * F, hy + 0.4 * s);
    ctx.closePath();
    ctx.fill();
  }
  // mane along the crest
  ctx.strokeStyle = coat.hair;
  ctx.lineWidth = 2.6 * s;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(nx - 1 * s * F, ny - 1 * s);
  ctx.quadraticCurveTo(nx + 4 * s * F, ny - 5 * s, hx - 0.5 * s * F, hy + 0.5 * s);
  ctx.stroke();
  ctx.lineCap = 'butt';

  // --- saddle blanket in the player colour --------------------------------
  ctx.fillStyle = playerColor;
  ctx.beginPath();
  ctx.moveTo(bx - 4 * s * F, by - 4.4 * s);
  ctx.lineTo(bx + 4.5 * s * F, by - 3.6 * s);
  ctx.lineTo(bx + 3.5 * s * F, by + 2.2 * s);
  ctx.lineTo(bx - 5 * s * F, by + 1.4 * s);
  ctx.closePath();
  ctx.fill();
  ctx.fillStyle = shade(playerColor, -55);
  ctx.fillRect(bx - 2 * s * F - 1 * s, by - 4.6 * s, 2 * s, 1.6 * s);

  // --- near legs ----------------------------------------------------------
  leg(7.5, 2.2 * s, swing * 0.75, 12, coat.body);        // near fore
  leg(-5.5, 2.2 * s, swing2 * 0.75, 12, coat.body);      // near hind
}

// ---------------------------------------------------------------------------
// Villager work animations.
//
// Each action gets its own tool, swing arc and tempo, driven by `u.anim` (which
// the simulation advances only while the unit is actually working). So a
// villager standing at a tree really is swinging, and one that stopped is not.
// ---------------------------------------------------------------------------
const ACTIONS = {
  chop:   { tool: 'axe',     from: -1.15, to: 0.55, speed: 1.0, lean: 0.10, dust: '#6b4a24' },
  mine:   { tool: 'pick',    from: -1.35, to: 0.45, speed: 0.85, lean: 0.16, dust: '#b0b0bb' },
  forage: { tool: 'hand',    from: -0.15, to: 0.75, speed: 0.7, lean: 0.42, dust: null },
  farm:   { tool: 'hoe',     from: -0.80, to: 0.65, speed: 0.75, lean: 0.34, dust: '#7a6238' },
  hunt:   { tool: 'spear',   from: -0.45, to: 0.35, speed: 1.25, lean: 0.14, dust: null },
  build:  { tool: 'hammer',  from: -0.95, to: 0.35, speed: 1.5, lean: 0.12, dust: '#c9b98c' },
};

function drawTool(ctx, kind, hx, hy, ang, s) {
  const c = Math.cos(ang), sn = Math.sin(ang);
  const len = kind === 'spear' ? 17 : kind === 'hoe' ? 14 : 12;
  const ex = hx + c * len * s, ey = hy + sn * len * s;

  if (kind === 'hand') return;                       // bare-handed picking

  ctx.strokeStyle = '#8a6533';                       // wooden handle
  ctx.lineWidth = 2.3 * s;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.moveTo(hx, hy);
  ctx.lineTo(ex, ey);
  ctx.stroke();
  ctx.lineCap = 'butt';

  const px = -sn, py = c;                            // perpendicular to the shaft
  ctx.fillStyle = kind === 'hoe' ? '#6d5636' : '#dfe4ec';
  ctx.strokeStyle = 'rgba(30,30,36,.55)';
  ctx.lineWidth = 1 * s;
  ctx.beginPath();
  if (kind === 'axe') {
    ctx.moveTo(ex + px * 4.2 * s, ey + py * 4.2 * s);
    ctx.lineTo(ex + c * 5.0 * s, ey + sn * 5.0 * s);
    ctx.lineTo(ex - px * 4.2 * s, ey - py * 4.2 * s);
    ctx.lineTo(ex - c * 1.2 * s, ey - sn * 1.2 * s);
  } else if (kind === 'pick') {
    ctx.moveTo(ex + px * 5.4 * s, ey + py * 5.4 * s);
    ctx.lineTo(ex + c * 1.6 * s, ey + sn * 1.6 * s);
    ctx.lineTo(ex - px * 5.4 * s, ey - py * 5.4 * s);
    ctx.lineTo(ex - c * 1.4 * s, ey - sn * 1.4 * s);
  } else if (kind === 'hammer') {
    ctx.rect(ex - 3.2 * s, ey - 2.8 * s, 6.4 * s, 5.6 * s);
  } else if (kind === 'hoe') {
    ctx.moveTo(ex, ey);
    ctx.lineTo(ex + px * 4.4 * s, ey + py * 4.4 * s);
    ctx.lineTo(ex + px * 4.0 * s + c * 2.4 * s, ey + py * 4.0 * s + sn * 2.4 * s);
    ctx.lineTo(ex + c * 2.2 * s, ey + sn * 2.2 * s);
  } else if (kind === 'spear') {
    ctx.moveTo(ex + c * 4.5 * s, ey + sn * 4.5 * s);
    ctx.lineTo(ex + px * 1.7 * s, ey + py * 1.7 * s);
    ctx.lineTo(ex - px * 1.7 * s, ey - py * 1.7 * s);
  }
  ctx.closePath();
  ctx.fill();
  ctx.stroke();
}

// Sleepy "z"s drifting up from an idle villager.
function drawIdleZs(ctx, p, s, seed) {
  const t = G.time * 0.55 + seed * 0.37;
  ctx.font = `bold ${Math.round(9 * s)}px Georgia, serif`;
  ctx.textAlign = 'center';
  for (let i = 0; i < 3; i++) {
    const k = (t + i * 0.33) % 1;                     // 0..1 lifetime
    const a = Math.sin(k * Math.PI);                  // fade in and out
    if (a <= 0.02) continue;
    ctx.globalAlpha = a * 0.85;
    ctx.fillStyle = '#e8f0ff';
    ctx.fillText('z',
      p.x + 7 * s + Math.sin(k * 4 + i) * 3 * s,
      p.y - 20 * s - k * 20 * s);
  }
  ctx.globalAlpha = 1;
  ctx.textAlign = 'left';
}

const CarryIcon = { img: {} };

function carryIcon(res) {
  if (res in CarryIcon.img) return CarryIcon.img[res];
  let img = null;
  try {
    if (typeof document !== 'undefined' && typeof XMLSerializer === 'function') {
      const xml = new XMLSerializer().serializeToString(resIconSvg(res, 24));
      img = new Image();
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(xml);
    }
  } catch (e) { img = null; }             // no DOM in the headless tests
  CarryIcon.img[res] = img;
  return img;
}

function drawUnit(ctx, u) {
  const z = Cam.zoom;
  const p = toScreen(u.x, u.y);
  const color = G.players[u.owner].color;
  const s = z;

  // shadow
  ctx.fillStyle = 'rgba(0,0,0,0.25)';
  ctx.beginPath();
  ctx.ellipse(p.x, p.y + 1 * s, 7 * s, 3.4 * s, 0, 0, Math.PI * 2);
  ctx.fill();

  // A ship or a siege engine covers more than the tile it stands on. Nothing
  // special is needed for that: the sheet knows its own cell and where the
  // origin sits inside it, so the hull hangs off the tile the same way a
  // building's roof does.
  const facing = Math.cos(u.facing) >= 0 ? 1 : -1;
  const bigSprite = (u.def.ship || u.def.siege)
    && drawVillagerSprite(ctx, u, p, s, color, facing, false);
  if (u.def.ship) {
    if (!bigSprite) drawShip(ctx, u, p, s, color);
    return;
  }

  const bob = Math.sin(u.anim) * 1.2 * s;
  const isVill = u.type === 'villager';
  const h = (u.def.siege ? 12 : isVill ? 16 : 18) * s;

  if (u.def.siege) {
    if (bigSprite) { /* the sheet already carries frame, wheels and arm */ } else {
    ctx.fillStyle = '#6b4c2a';
    ctx.fillRect(p.x - 11 * s, p.y - 12 * s, 22 * s, 11 * s);
    ctx.fillStyle = '#3c2b17';
    ctx.beginPath(); ctx.arc(p.x - 7 * s, p.y - 1 * s, 3.5 * s, 0, Math.PI * 2);
    ctx.arc(p.x + 7 * s, p.y - 1 * s, 3.5 * s, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = color;
    ctx.fillRect(p.x - 11 * s, p.y - 15 * s, 22 * s, 3.5 * s);
    }
  } else {
    const dx = Math.cos(u.facing) >= 0 ? 1 : -1;
    const act = isVill ? ACTIONS[u.act] : null;
    const resting = isVill && !u.act && u.order.type === 'idle';

    // Where a rendered sheet exists it replaces the vector figure entirely.
    // Everything after this block -- carried goods, health, selection -- still
    // applies, so the two paths stay interchangeable.
    const sprited = !u.def.siege
      && drawVillagerSprite(ctx, u, p, s, color, dx, resting);
    if (u.def.cavalry && !sprited) {
      drawHorse(ctx, p, s, dx, u, color);
    }

    // Resting villagers sit down; working ones lean into the swing.
    const sit = resting ? 6 * s : 0;
    const lean = act ? act.lean : 0;
    const baseY = (u.def.cavalry ? p.y - 15 * s : p.y - 2 * s) + sit;
    const bodyH = resting ? h * 0.62 : h;
    const tilt = lean * dx;                    // shifts the shoulders forward

    if (sprited) {
      // the sheet already carries the body, the tool and the stance
    } else if (resting) {                      // legs stretched out in front
      ctx.strokeStyle = '#7a5c33';
      ctx.lineWidth = 2.2 * s;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(p.x, baseY);
      ctx.lineTo(p.x + dx * 7 * s, baseY + 1.5 * s);
      ctx.stroke();
      ctx.lineCap = 'butt';
    }

    const shoulderX = p.x + tilt * 10 * s;
    if (!sprited) {
      // body
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.moveTo(p.x - 4.5 * s, baseY + bob);
      ctx.lineTo(p.x + 4.5 * s, baseY + bob);
      ctx.lineTo(shoulderX + 3.2 * s, baseY - bodyH + bob);
      ctx.lineTo(shoulderX - 3.2 * s, baseY - bodyH + bob);
      ctx.closePath();
      ctx.fill();

      // head
      const headX = shoulderX + tilt * 4 * s;
      const headY = baseY - bodyH - 3 * s + bob;
      ctx.fillStyle = '#e2b98f';
      ctx.beginPath();
      ctx.arc(headX, headY, 3.2 * s, 0, Math.PI * 2);
      ctx.fill();
      // helmet / hat
      ctx.fillStyle = isVill ? '#8a6b3f' : shade(color, -60);
      ctx.beginPath();
      ctx.arc(headX, headY - 1 * s, 3.4 * s, Math.PI, Math.PI * 2);
      ctx.fill();
    }

    if (act && !sprited) {
      // swing the tool along its arc; u.anim only advances while working
      const phase = (Math.sin(u.anim * act.speed) + 1) / 2;
      const ang = U.lerp(act.from, act.to, phase) * dx + (dx < 0 ? Math.PI : 0);
      const hx = shoulderX + dx * 3 * s, hy = baseY - bodyH * 0.62 + bob;
      drawTool(ctx, act.tool, hx, hy, ang, s);
      // a puff of debris at the bottom of each stroke
      if (act.dust && phase > 0.88) {
        ctx.fillStyle = act.dust;
        ctx.globalAlpha = 0.55;
        for (let i = 0; i < 3; i++) {
          ctx.beginPath();
          ctx.arc(p.x + dx * (9 + i * 2.5) * s, baseY - (1 + i * 1.6) * s, (1.6 - i * 0.35) * s, 0, Math.PI * 2);
          ctx.fill();
        }
        ctx.globalAlpha = 1;
      }
    } else if (!isVill && !sprited) {
      // soldier weapon -- only the vector stand-in needs one drawn on; a
      // sheet already has the sword, the pike or the bow in his hands
      ctx.strokeStyle = '#d8d8e0';
      ctx.lineWidth = 1.7 * s;
      ctx.beginPath();
      if (u.def.ranged) {
        ctx.arc(p.x + dx * 6 * s, baseY - bodyH * 0.55 + bob, 5 * s, -1.1, 1.1);
      } else {
        ctx.moveTo(p.x + dx * 5 * s, baseY - 2 * s + bob);
        ctx.lineTo(p.x + dx * 7 * s, baseY - bodyH - 4 * s + bob);
      }
      ctx.stroke();
    }

    if (resting) drawIdleZs(ctx, p, s, u.id);
  }

  // What he is carrying, as the good itself. src/res_icons.js already draws
  // all 43 of them for the resource bar; rasterising one per kind and caching
  // it costs nothing and beats a coloured square.
  if (u.carrying && u.carrying.amount > 0.5) {
    const ic = carryIcon(u.carrying.res);
    if (ic && ic.complete && ic.naturalWidth) {
      ctx.drawImage(ic, p.x + 3 * s, p.y - 26 * s, 11 * s, 11 * s);
    } else {
      ctx.fillStyle = resColor(u.carrying.res);
      ctx.fillRect(p.x + 5 * s, p.y - 20 * s, 5 * s, 5 * s);
    }
  }

  // health bar
  if (u.hp < u.maxHp) {
    drawBar(ctx, p.x - 11 * s, p.y - 30 * s, 22 * s, 3.5 * s, u.hp / u.maxHp, '#3fbf4f');
  }

  // selection ring
  if (G.selection.has('u' + u.id)) {
    ctx.strokeStyle = '#e8f5c8';
    ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, 11 * s, 5.5 * s, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
}
