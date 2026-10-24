// ---------------------------------------------------------------------------
// render_square.js - the village square beside every town centre: trodden
// earth, the camp fire with the village pot slung over it, benches to sit on
// and the firewood the fire is fed from.
//
// Two passes, because the pieces belong to different layers. The bare earth is
// flat and is painted with the roads, before anything is depth-sorted, so
// people walk over it. Everything that stands up off the ground takes its own
// turn in the draw list at its own depth -- a bench on the near side of the
// square has to cover the fire, and the one behind it must not.
//
// The furniture is modelled and rendered in Blender like every other prop
// (build_campfire and friends in tools/blender_props.py); only the glow and
// the smoke stay on canvas, because those are the parts that live. The fire's
// sheet is the one prop sheet whose columns are frames of a loop rather than
// interchangeable variants, and fireFrame() is what walks them.
//
// Where the square is -- and whether a town centre has one at all -- comes
// from villageSquare() in entities_building.js, the same function the
// villagers walk by, so the fire is always exactly where they sit.
// ---------------------------------------------------------------------------
'use strict';

// Where the furniture stands, as (angle round the ring, radius in tiles).
// The near side of the ring is left clear: a bench drawn in front of the fire
// would hide the one thing the square is built around.
const SQUARE_FURNITURE = [
  { kind: 'logbench', a: 0.62, r: 1.20, seed: 3 },
  { kind: 'logbench', a: 0.86, r: 1.20, seed: 11 },
  { kind: 'logbench', a: 0.14, r: 1.20, seed: 6 },
  { kind: 'woodpile', a: 0.36, r: 1.40, seed: 9 },
];

// Frames a second the fire burns at. Fast enough to flicker, slow enough that
// six frames do not read as a strobe.
const FIRE_FPS = 9;

function fireFrame() {
  const cols = propCols('campfire');
  return cols ? Math.floor(G.time * FIRE_FPS) % cols : -1;
}

function squareSeen(sq) {
  const fog = G.viewFog;
  if (G.revealAll || !fog) return true;
  return fog.isExplored(Math.floor(sq.x), Math.floor(sq.y));
}

// world circle -> screen polygon (a circle on the ground is an ellipse on an
// isometric screen, and sampling it beats getting the axes wrong by hand)
function groundRing(ctx, sq, r, steps) {
  ctx.beginPath();
  for (let i = 0; i < steps; i++) {
    const a = (i / steps) * Math.PI * 2;
    const p = toScreen(sq.x + Math.cos(a) * r, sq.y + Math.sin(a) * r);
    if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y);
  }
  ctx.closePath();
}

// Every piece that has to be depth-sorted, the fire first. `id` is what the
// prop sheet picks its variant and its mirror row from, so it is derived from
// the town centre and the piece's own seed: stable for the life of the
// building, and different from square to square.
function squarePieces(b) {
  const sq = villageSquare(b);
  if (!sq) return null;
  const out = [{ kind: 'campfire', x: sq.x, y: sq.y, id: b.id, fire: true }];
  for (const f of SQUARE_FURNITURE) {
    const a = f.a * Math.PI * 2;
    out.push({
      kind: f.kind,
      x: sq.x + Math.cos(a) * (SQUARE_R * f.r),
      y: sq.y + Math.sin(a) * (SQUARE_R * f.r),
      id: b.id * 31 + f.seed,
    });
  }
  return out;
}

// ---------------------------------------------------------------------------
// Ground pass: called once per frame, right after the roads.
// ---------------------------------------------------------------------------
function drawVillageSquares(ctx, bnd) {
  for (const b of G.buildings) {
    if (b.dead || !b.complete || b.type !== 'towncenter') continue;
    if (b.x + b.w < bnd.x0 - 6 || b.x > bnd.x1 + 6) continue;
    if (b.y + b.h < bnd.y0 - 6 || b.y > bnd.y1 + 6) continue;
    const sq = villageSquare(b);
    if (!sq || !squareSeen(sq)) continue;

    // earth beaten bare by everyone who has ever stood about here
    groundRing(ctx, sq, SQUARE_R + 1.10, 20);
    ctx.fillStyle = 'rgba(122,100,70,0.55)';
    ctx.fill();
    groundRing(ctx, sq, SQUARE_R + 0.5, 20);
    ctx.fillStyle = 'rgba(138,117,80,0.45)';
    ctx.fill();
  }
}

// ---------------------------------------------------------------------------
// Depth pass: one draw-list entry per piece, drawn where the scene reaches it.
// ---------------------------------------------------------------------------
function drawSquarePiece(ctx, it) {
  const z = Cam.zoom;
  const p = toScreen(it.x, it.y);
  if (it.fire) {
    // firelight on the ground, breathing with the flames
    const pulse = 0.8 + Math.sin(G.time * 2.3 + it.id) * 0.2;
    ctx.globalAlpha = 0.30 * pulse;
    ctx.fillStyle = '#ff9a40';
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, 22 * z, 11 * z, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalAlpha = 1;
  }

  if (!drawProp(ctx, { id: it.id }, p, z, it.kind, it.fire ? fireFrame() : -1)
      && it.fire) {
    drawFireFallback(ctx, p, z, it.id);        // no render on disk yet
  }

  if (it.fire) {
    // smoke, on the same drift a chimney's uses so the two read as one world
    const t = G.time * 0.5 + it.id * 0.37;
    for (let i = 0; i < 4; i++) {
      const k = (t + i * 0.25) % 1;
      ctx.globalAlpha = 0.32 * (1 - k);
      ctx.fillStyle = '#c8c4be';
      ctx.beginPath();
      ctx.arc(p.x + Math.sin(k * 5 + i) * 4 * z, p.y - 16 * z - k * 24 * z,
              (2 + k * 5) * z, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  }
}

// A fresh checkout has no rendered sheets, and a village square with nothing
// in the middle of it would look like a bug rather than a missing asset.
function drawFireFallback(ctx, p, z, id) {
  ctx.strokeStyle = '#5a4429';
  ctx.lineWidth = 3.2 * z;
  ctx.lineCap = 'round';
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.4;
    ctx.beginPath();
    ctx.moveTo(p.x + Math.cos(a) * 7 * z, p.y + Math.sin(a) * 3.4 * z);
    ctx.lineTo(p.x, p.y - 8 * z);
    ctx.stroke();
  }
  const flick = 1 + Math.sin(G.time * 7 + id) * 0.22;
  ctx.fillStyle = '#e8721c';
  ctx.beginPath();
  ctx.moveTo(p.x - 5 * z, p.y - 2 * z);
  ctx.lineTo(p.x, p.y - 14 * flick * z);
  ctx.lineTo(p.x + 5 * z, p.y - 2 * z);
  ctx.closePath();
  ctx.fill();
}
