# ---------------------------------------------------------------------------
# blender_villager.py - models a villager at human size, animates him, and
# renders the result down to sprite scale.
#
#   blender --background --factory-startup --python tools/blender_villager.py
#
# The figure is built at 1.74 m, not at the ~24 px he ends up as on screen.
# Modelling small to save work would only throw away the shading that survives
# the downscale: at four times supersampling, a seam or a fur edge that is a
# third of a pixel wide still shows up as a difference in tone, and that is
# what makes a 24 px figure look like a person rather than a coloured wedge.
#
# Everything the Stone Age villager wears follows the one Neolithic wardrobe
# that actually survived -- the Iceman's: a bearskin cap with a chin strap, a
# hide coat sewn out of light and dark goatskin panels, a belt with a pouch,
# separate leggings held up by garters, a loincloth and wide hide shoes. No
# woven cloth: it did not exist here yet, so the only textile is braided grass.
#
# The chop follows the Draved Wood felling experiments: a polished stone blade
# will shatter if it is swung like a steel axe, so the stroke is short and
# quick, driven from the elbow and wrist, biting a narrow notch low on the
# trunk. That is why this animation never lifts the axe overhead.
#
# One render produces a whole sprite sheet. The camera is orthographic, so an
# instance shifted by a whole number of pixels along the screen axes lands in
# its own cell exactly; the frames are laid out as a grid of copies and shot in
# a single pass rather than one file per frame.
# ---------------------------------------------------------------------------
import bpy
import json
import math
import os
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import blender_buildings as bb                      # geometry and material helpers

OUT_DIR = os.path.join(ROOT, 'assets', 'units')

# --- scale ------------------------------------------------------------------
# The buildings map one tile to 45.25 px. A villager has to read at about 24 px
# tall next to them, which fixes how many pixels a metre is worth.
PX_PER_M = 15.9
SS = 2                                              # supersampling; kept as the
                                                    # stored size, so 4x would be
                                                    # a gigabyte of decoded sheets
CELL_PAD = 3                                        # px of clear space per cell

RIGHT = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))
UPV = Vector((-0.35355339, 0.35355339, 0.8660254))
VIEW = RIGHT.cross(UPV).normalized()

# Screen right is game direction (+1,-1), which the renders put on Blender
# (+1,+1). Facing exactly that way is a trap: in a 2:1 projection the axis
# across the shoulders then points straight up the screen, so a man in profile
# renders as an edge-on board with his face hidden behind his own cheek. Every
# isometric game solves this the same way -- turn him a third of the way back
# toward the camera and show a three-quarter view.
_TURN = math.radians(36)
_SIDE = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0))
_FWD = Vector((math.cos(math.radians(45)), -math.sin(math.radians(45)), 0))
FACING = {'r': (_SIDE * math.cos(_TURN) + _FWD * math.sin(_TURN)).normalized(),
          'l': (-_SIDE * math.cos(_TURN) + _FWD * math.sin(_TURN)).normalized()}

# Four real directions, for anything whose front and back differ enough that a
# mirrored side view will not do -- a horse above all. These are the four
# cardinal *world* directions, and the happy accident of an isometric camera is
# that all four of them already come out as three-quarter views: each sits 45
# degrees off the line of sight, so none is ever the edge-on profile that
# flattens a figure into a board.
#
#   e = game +x (screen right-down)      s = game +y (screen left-down)
#   w = game -x (screen left-up)         n = game -y (screen right-up)
FACING.update({'e': Vector((1.0, 0.0, 0.0)), 's': Vector((0.0, -1.0, 0.0)),
               'w': Vector((-1.0, 0.0, 0.0)), 'n': Vector((0.0, 1.0, 0.0))})

# The four diagonals between them, for anything that has to *turn* rather than
# just face one of four ways. A rider crossing the map at 22 degrees off north
# snapped a whole quadrant on the four-row sheet and visibly slid sideways; with
# eight rows the worst error is 22.5 degrees and the eye stops noticing.
#
# Game (gx, gy) is Blender (gx, -gy), so these are the game compass points:
#   se = +x+y   sw = -x+y   nw = -x-y   ne = +x-y
#
# Unlike the cardinals these are not all three-quarter views. The camera looks
# along azimuth 135 degrees, so ne and sw stand broadside to it -- the full side
# view -- while se comes head-on and nw goes away tail-on. That is the price of
# true directions, and it is the right price: a horse whose body points
# somewhere other than where it walks reads as a skid, and a head-on horse is a
# real view that a mirrored side never was.
_D = math.sqrt(0.5)
FACING.update({'se': Vector((_D, -_D, 0.0)), 'sw': Vector((-_D, -_D, 0.0)),
               'nw': Vector((-_D, _D, 0.0)), 'ne': Vector((_D, _D, 0.0))})
FACINGS_2 = ('r', 'l')
FACINGS_4 = ('e', 's', 'w', 'n')
# In order of increasing game angle: row i faces i * 45 degrees from +x.
FACINGS_8 = ('e', 'se', 's', 'sw', 'w', 'nw', 'n', 'ne')


# ---------------------------------------------------------------------------
# skeleton
# ---------------------------------------------------------------------------
def ik(sho, hand, upper, fore, bend):
    """Elbow position for an arm reaching from `sho` to `hand`.

    Two-bone inverse kinematics in the plane spanned by the arm and `bend`;
    posing shoulder and elbow angles by hand for every keyframe would drift out
    of the grip within two frames.
    """
    d = hand - sho
    L = max(1e-4, min(d.length, upper + fore - 1e-3))
    u = d / d.length if d.length > 1e-6 else Vector((0, 0, -1))
    x = (L * L + upper * upper - fore * fore) / (2 * L)
    y = math.sqrt(max(0.0, upper * upper - x * x))
    n = (bend - u * bend.dot(u))
    n = n.normalized() if n.length > 1e-6 else Vector((0, 0, 1))
    return sho + u * x + n * y


def _key(t, keys):
    """Piecewise-linear lookup over a wrapping list of (t, value) pairs."""
    t = t % 1.0
    for i in range(len(keys)):
        t0, v0 = keys[i]
        t1, v1 = keys[(i + 1) % len(keys)]
        span = (t1 - t0) % 1.0 or 1.0
        if (t - t0) % 1.0 <= span:
            u = ((t - t0) % 1.0) / span
            u = u * u * (3 - 2 * u)                 # smoothstep, so it eases
            return v0 + (v1 - v0) * u
    return keys[0][1]


# ---------------------------------------------------------------------------
# the movements
#
# Each is a table of keyframes over one loop, read with smoothstep between
# them. Defaults fill in whatever an action does not mention, so a table only
# has to say what actually moves.
#
#   gf, gz  where the hands hold the tool: forward offset and height
#   haft    angle of the shaft, measured up from the forward horizontal
#   lean    how far the torso is tipped over the work
#   knee    how much the legs give under it
#   fa, fb  the two feet, forward of the hips;  la, lb  how far they lift
#   arm     swing of a free arm
# ---------------------------------------------------------------------------
DEFAULTS = {'gf': 0.22, 'gz': 1.00, 'haft': 0.0, 'lean': 6.0, 'knee': 0.0,
            'fa': -0.17, 'fb': 0.15, 'la': 0.0, 'lb': 0.0, 'arm': 0.0,
            'hf': 0.0, 'sit': 0.0, 'freehand': 0.0, 'draw': 0.0,
            'ofx': 0.0, 'ofz': 0.0, 'ride': 0.0, 'hipz': 0.0}

# Short and low throughout: a polished stone blade shatters if it is swung like
# a steel axe, so the stroke comes from the elbow and the axe never goes
# overhead. (Draved Wood felling experiments.)
CHOP = {
    'gf':   [(0.00, 0.32), (0.10, 0.26), (0.42, 0.10), (0.55, 0.14), (0.80, 0.26), (0.93, 0.32)],
    'gz':   [(0.00, 0.96), (0.10, 1.03), (0.42, 1.28), (0.55, 1.30), (0.80, 1.14), (0.93, 0.95)],
    'haft': [(0.00, -34.0), (0.10, 6.0), (0.42, 118.0), (0.55, 133.0), (0.80, 44.0), (0.93, -36.0)],
    'lean': [(0.00, 24.0), (0.10, 17.0), (0.42, 3.0), (0.55, -4.0), (0.80, 13.0), (0.93, 25.0)],
    'knee': [(0.00, 0.15), (0.10, 0.09), (0.42, 0.02), (0.55, 0.00), (0.80, 0.06), (0.93, 0.17)],
}

# Antler pick against a chalk face: it is jabbed and levered, not swung. The
# arc stays small and the miner stays crouched over the work.
MINE = {
    'gf':   [(0.00, 0.30), (0.18, 0.20), (0.45, 0.16), (0.72, 0.28), (0.88, 0.32)],
    'gz':   [(0.00, 0.74), (0.18, 0.96), (0.45, 1.04), (0.72, 0.84), (0.88, 0.72)],
    'haft': [(0.00, -46.0), (0.18, 10.0), (0.45, 38.0), (0.72, -22.0), (0.88, -48.0)],
    'lean': [(0.00, 40.0), (0.18, 30.0), (0.45, 24.0), (0.72, 36.0), (0.88, 41.0)],
    'knee': [(0.00, 0.42), (0.18, 0.30), (0.45, 0.24), (0.72, 0.38), (0.88, 0.44)],
    'fa': [(0.0, -0.22)], 'fb': [(0.0, 0.20)],
}

# Hoeing: the adze comes up only to chest height and is pulled back through the
# soil, and the whole body rocks with it.
FARM = {
    'gf':   [(0.00, 0.34), (0.14, 0.30), (0.44, 0.18), (0.62, 0.20), (0.86, 0.32)],
    'gz':   [(0.00, 0.78), (0.14, 0.90), (0.44, 1.18), (0.62, 1.20), (0.86, 0.80)],
    'haft': [(0.00, -52.0), (0.14, -20.0), (0.44, 66.0), (0.62, 78.0), (0.86, -50.0)],
    'lean': [(0.00, 38.0), (0.14, 30.0), (0.44, 12.0), (0.62, 8.0), (0.86, 37.0)],
    'knee': [(0.00, 0.30), (0.14, 0.22), (0.44, 0.08), (0.62, 0.06), (0.86, 0.30)],
}

# Picking into a basket on the hip: stoop, take, straighten, drop it in.
FORAGE = {
    'gf':   [(0.00, 0.40), (0.22, 0.44), (0.42, 0.30), (0.60, 0.06), (0.80, 0.16)],
    'gz':   [(0.00, 0.34), (0.22, 0.26), (0.42, 0.60), (0.60, 0.86), (0.80, 0.52)],
    'lean': [(0.00, 52.0), (0.22, 58.0), (0.42, 34.0), (0.60, 10.0), (0.80, 40.0)],
    'knee': [(0.00, 0.46), (0.22, 0.52), (0.42, 0.30), (0.60, 0.10), (0.80, 0.36)],
    'freehand': [(0.00, 0.10), (0.50, -0.06), (0.80, 0.08)],
}

# A thrusting spear, held level and jabbed short: throwing it would lose it.
HUNT = {
    'gf':   [(0.00, 0.06), (0.30, -0.04), (0.52, 0.30), (0.62, 0.34), (0.85, 0.10)],
    'gz':   [(0.00, 1.06), (0.30, 1.12), (0.52, 1.00), (0.62, 0.98), (0.85, 1.05)],
    'haft': [(0.00, 8.0), (0.30, 16.0), (0.52, -6.0), (0.62, -8.0), (0.85, 6.0)],
    'lean': [(0.00, 8.0), (0.30, -6.0), (0.52, 20.0), (0.62, 22.0), (0.85, 10.0)],
    'knee': [(0.00, 0.12), (0.30, 0.06), (0.52, 0.22), (0.62, 0.24), (0.85, 0.14)],
    'fa': [(0.0, -0.26)], 'fb': [(0.0, 0.24)],
}

# Driving stakes with a wooden mallet: quick, close, from the wrist.
BUILD = {
    'gf':   [(0.00, 0.30), (0.16, 0.24), (0.46, 0.14), (0.60, 0.16), (0.86, 0.29)],
    'gz':   [(0.00, 0.86), (0.16, 0.98), (0.46, 1.24), (0.60, 1.26), (0.86, 0.85)],
    'haft': [(0.00, -30.0), (0.16, 12.0), (0.46, 96.0), (0.60, 104.0), (0.86, -28.0)],
    'lean': [(0.00, 30.0), (0.16, 22.0), (0.46, 8.0), (0.60, 6.0), (0.86, 30.0)],
    'knee': [(0.00, 0.24), (0.16, 0.16), (0.46, 0.04), (0.60, 0.03), (0.86, 0.25)],
}

# Two strides per loop, so the cycle reads at whatever speed the game runs.
WALK = {
    'fa':   [(0.00, 0.26), (0.25, 0.02), (0.50, -0.26), (0.75, 0.00)],
    'fb':   [(0.00, -0.26), (0.25, 0.00), (0.50, 0.26), (0.75, 0.02)],
    'la':   [(0.00, 0.00), (0.12, 0.00), (0.36, 0.10), (0.50, 0.02), (0.75, 0.00)],
    'lb':   [(0.00, 0.02), (0.25, 0.00), (0.62, 0.00), (0.86, 0.10), (0.99, 0.02)],
    'arm':  [(0.00, -0.22), (0.50, 0.22), (0.99, -0.20)],
    'lean': [(0.0, 9.0)],
    'knee': [(0.00, 0.06), (0.25, 0.14), (0.50, 0.06), (0.75, 0.14)],
}

# Standing about: barely anything, but not a statue either.
STAND = {
    'lean': [(0.00, 5.0), (0.50, 7.5), (0.99, 5.0)],
    'knee': [(0.00, 0.02), (0.50, 0.05), (0.99, 0.02)],
    'arm':  [(0.00, 0.02), (0.50, -0.02), (0.99, 0.02)],
    'fa': [(0.0, -0.10)], 'fb': [(0.0, 0.09)],
}

# Sitting on the ground, knees up, breathing. The canvas puts the sleepy "z"s
# above him, so the pose only has to look settled.
IDLE = {
    'sit':  [(0.0, 1.0)],
    'lean': [(0.00, -14.0), (0.50, -10.0), (0.99, -14.0)],
    'fa': [(0.0, 0.52)], 'fb': [(0.0, 0.40)],
    'arm':  [(0.00, 0.30), (0.50, 0.34), (0.99, 0.30)],
}

# action -> keyframes, tool, hands on it, frame count, seconds per loop
# Which sheets are shot as real world directions instead of a side view and its
# mirror. Walking is the one movement a villager does across open ground, and
# two rows meant a man carrying wood up the screen still walked in profile --
# the same skid the cavalry had before it got eight rows. Working stays at two:
# a man at a tree stands where the tree is, and the swing reads from the side.
MOVE_FACINGS = {'walk': FACINGS_8}

MOVES = {
    'chop':   (CHOP, 'axe', 2, 14, 1.05),
    'mine':   (MINE, 'pick', 2, 14, 1.15),
    'farm':   (FARM, 'hoe', 2, 14, 1.30),
    'forage': (FORAGE, None, 1, 16, 1.60),
    'hunt':   (HUNT, 'spear', 2, 12, 0.90),
    'build':  (BUILD, 'maul', 2, 14, 0.85),
    'walk':   (WALK, None, 0, 16, 0.90),
    'stand':  (STAND, None, 0, 6, 3.20),
    'idle':   (IDLE, None, 0, 8, 4.00),
}


def poser_from(table, tool, hands, basket=False):
    """A pose function from a raw keyframe table -- what the soldier and
    cavalry modules build their movements out of."""
    def pose(t):
        p = dict(DEFAULTS)
        for k, val in table.items():
            p[k] = _key(t, val)
        p['tool'] = tool
        p['hands'] = hands
        p['basket'] = basket
        return p
    return pose


def poser(action):
    keys, tool, hands, _frames, _period = MOVES[action]
    return poser_from(keys, tool, hands, basket=action == 'forage')


# ---------------------------------------------------------------------------
# the figure
# ---------------------------------------------------------------------------
HAFT = 0.63          # ash haft, the length of the Danish bog find
UPPER, FORE = 0.30, 0.28
SEG = 14             # cross-section resolution of every organic form


# ---------------------------------------------------------------------------
# organic geometry
#
# A body cannot be assembled out of boxes and prisms. Everything below the
# tools is lofted instead: rings of ellipses threaded along a curve, welded
# into a tube and shaded smooth, with the ends closed by quarter-circle caps
# so a limb finishes in a rounded end rather than a lid. That single primitive
# covers arms, legs, torso, neck, fingers and the last of a shoe.
# ---------------------------------------------------------------------------
def smooth_mesh(name, verts, faces, material):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    obj = bpy.data.objects.new(name, me)
    obj.data.materials.append(material)
    bpy.context.collection.objects.link(obj)
    return obj


def _frame(ax, hint):
    """A cross-section basis perpendicular to `ax`, biased toward `hint`."""
    u = hint - ax * hint.dot(ax)
    if u.length < 1e-6:
        alt = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
        u = alt - ax * alt.dot(ax)
    u.normalize()
    return u, ax.cross(u).normalized()


def _rad(r):
    return (float(r), float(r)) if isinstance(r, (int, float)) else (float(r[0]), float(r[1]))


def tube(name, pts, radii, material, hint, seg=SEG, round0=True, round1=True, caps=3):
    """A smooth tube through `pts` with an ellipse of `radii` at each point."""
    pts = [Vector(p) for p in pts]
    radii = [_rad(r) for r in radii]
    rings = []

    def tangent(i):
        if i == 0:
            d = pts[1] - pts[0]
        elif i == len(pts) - 1:
            d = pts[-1] - pts[-2]
        else:
            d = pts[i + 1] - pts[i - 1]
        return d.normalized()

    if round0:
        ax = tangent(0)
        ru, rv = radii[0]
        for k in range(caps, 0, -1):
            a = math.pi / 2 * k / (caps + 0.0)
            rings.append((pts[0] - ax * (ru * math.cos(a)),
                          ax, ru * math.sin(a), rv * math.sin(a), hint))
    for i, p in enumerate(pts):
        ru, rv = radii[i]
        rings.append((p, tangent(i), ru, rv, hint))
    if round1:
        ax = tangent(len(pts) - 1)
        ru, rv = radii[-1]
        for k in range(1, caps + 1):
            a = math.pi / 2 * k / (caps + 0.0)
            rings.append((pts[-1] + ax * (ru * math.cos(math.pi / 2 - a)),
                          ax, ru * math.cos(a), rv * math.cos(a), hint))

    verts, faces = [], []
    for (c, ax, ru, rv, h) in rings:
        u, v = _frame(ax, h)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            p = c + u * (math.cos(a) * max(ru, 1e-4)) + v * (math.sin(a) * max(rv, 1e-4))
            verts.append((p.x, p.y, p.z))
    n = len(rings)
    for r in range(n - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((r * seg + i, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + i))
    faces.append(tuple(range(seg - 1, -1, -1)))
    faces.append(tuple(range((n - 1) * seg, n * seg)))
    return smooth_mesh(name, verts, faces, material)


def limb(name, p0, p1, r0, r1, material, hint, bulge=1.06, seg=SEG, round0=True, round1=True):
    """A tapered limb with a little muscle in the middle."""
    p0, p1 = Vector(p0), Vector(p1)
    pts, radii = [], []
    for k in range(4):
        t = k / 3.0
        pts.append(p0.lerp(p1, t))
        b = 1.0 + (bulge - 1.0) * math.sin(t * math.pi)
        radii.append(((r0 + (r1 - r0) * t) * b, (r0 + (r1 - r0) * t) * b))
    return tube(name, pts, radii, material, hint, seg=seg, round0=round0, round1=round1)


def ball(name, c, rx, ry, rz, material, u, v, seg=SEG, rings=9):
    """An ellipsoid in the (u, v, u x v) frame -- skulls, heels, knuckles."""
    c = Vector(c)
    w = u.cross(v).normalized()
    verts, faces = [], []
    for r in range(rings + 1):
        th = math.pi * r / rings
        rr, zz = math.sin(th), -math.cos(th)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            p = (c + u * (math.cos(a) * rr * rx) + v * (math.sin(a) * rr * ry) + w * (zz * rz))
            verts.append((p.x, p.y, p.z))
    for r in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((r * seg + i, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + i))
    return smooth_mesh(name, verts, faces, material)


def patch(name, pts, radii, material, hint, a0, a1, lift=0.012, seg=8):
    """A curved panel lying on the surface of a tube.

    The coat is sewn from light and dark hides, and a flat strip stuck on a
    round body reads as a plank. This follows the same rings the body does, a
    finger's width proud of them.
    """
    pts = [Vector(p) for p in pts]
    radii = [_rad(r) for r in radii]
    verts, faces = [], []
    for i, p in enumerate(pts):
        ax = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u, v = _frame(ax, hint)
        ru, rv = radii[i]
        for k in range(seg + 1):
            a = a0 + (a1 - a0) * k / seg
            q = p + u * (math.cos(a) * (ru + lift)) + v * (math.sin(a) * (rv + lift))
            verts.append((q.x, q.y, q.z))
    w = seg + 1
    for r in range(len(pts) - 1):
        for k in range(seg):
            faces.append((r * w + k, r * w + k + 1, (r + 1) * w + k + 1, (r + 1) * w + k))
    return smooth_mesh(name, verts, faces, material)


# ---------------------------------------------------------------------------
# the eight wardrobes
#
# The skeleton and every movement table stay the same across the ages; what
# changes is what he wears and what he holds. Each entry says how long the
# garment is, what shape it takes, what covers his legs and head, and which
# metal his tools are made of.
#
#   0 Steinzeit   the Iceman's kit: sewn goatskin coat, bearskin cap, hide
#                 shoes, a polished stone blade in an antler sleeve
#   1 Bronzezeit  Borum Eshoej: woollen kilt and cloak over a bare chest, a
#                 leather belt and the thick piled wool cap
#   2 Eisenzeit   Thorsberg: a fitted wool tunic with narrow sleeves and a boat
#                 neck over wool twill trousers
#   3 Dunkle Zeit knee-length wool tunic over linen, leg wraps, a plain hood
#   4 Feudalzeit  the cotte, hose, and a linen coif tied under the chin
#   5 Ritterzeit  shorter fitted cotte, hood with a liripipe, turnshoes
#   6 Renaissance doublet and jerkin, knee breeches, a flat cap
#   7 Imperialzeit a labourer's linen smock over waistcoat and breeches,
#                 stockings, buckled shoes and a round hat
# ---------------------------------------------------------------------------
KITS = {
    0: dict(cloth=(0.70, 0.57, 0.38), cloth2=(0.36, 0.25, 0.15), trews=(0.50, 0.38, 0.24),
            shoe=(0.33, 0.26, 0.19), accent=(0.72, 0.66, 0.40),
            garment='hide', hem=-0.20, collar='fur', legs='leggings', head='furcap',
            foot='hide', metal='stone', panels=True),
    1: dict(cloth=(0.46, 0.36, 0.24), cloth2=(0.33, 0.25, 0.17), trews=(0.84, 0.63, 0.45),
            shoe=(0.36, 0.28, 0.20), accent=(0.30, 0.22, 0.14),
            garment='kilt', hem=-0.14, collar='cloak', legs='bare', head='pilecap',
            foot='hide', metal='bronze', panels=False),
    2: dict(cloth=(0.60, 0.52, 0.35), cloth2=(0.34, 0.30, 0.22), trews=(0.42, 0.38, 0.30),
            shoe=(0.32, 0.25, 0.18), accent=(0.66, 0.30, 0.22),
            garment='tunic', hem=-0.02, collar='boat', legs='trousers', head='bare',
            foot='turnshoe', metal='iron', panels=False),
    3: dict(cloth=(0.44, 0.42, 0.34), cloth2=(0.30, 0.28, 0.22), trews=(0.56, 0.50, 0.38),
            shoe=(0.30, 0.23, 0.17), accent=(0.52, 0.34, 0.22),
            garment='tunic', hem=-0.12, collar='plain', legs='wraps', head='hood',
            foot='turnshoe', metal='iron', panels=False),
    4: dict(cloth=(0.42, 0.34, 0.52), cloth2=(0.28, 0.23, 0.36), trews=(0.62, 0.58, 0.46),
            shoe=(0.28, 0.22, 0.16), accent=(0.86, 0.84, 0.76),
            garment='cotte', hem=-0.16, collar='plain', legs='hose', head='coif',
            foot='turnshoe', metal='steel', panels=False),
    5: dict(cloth=(0.30, 0.42, 0.32), cloth2=(0.20, 0.30, 0.22), trews=(0.52, 0.34, 0.30),
            shoe=(0.26, 0.20, 0.15), accent=(0.72, 0.60, 0.26),
            garment='cotte', hem=-0.06, collar='plain', legs='hose', head='liripipe',
            foot='turnshoe', metal='steel', panels=False),
    6: dict(cloth=(0.30, 0.26, 0.24), cloth2=(0.46, 0.36, 0.24), trews=(0.34, 0.30, 0.28),
            shoe=(0.22, 0.18, 0.14), accent=(0.80, 0.78, 0.70),
            garment='doublet', hem=0.06, collar='plain', legs='breeches', head='flatcap',
            foot='buckle', metal='steel', panels=False),
    7: dict(cloth=(0.76, 0.73, 0.64), cloth2=(0.40, 0.32, 0.24), trews=(0.44, 0.38, 0.30),
            shoe=(0.20, 0.16, 0.13), accent=(0.34, 0.30, 0.26),
            garment='smock', hem=-0.10, collar='plain', legs='breeches', head='roundhat',
            foot='buckle', metal='steel', panels=False),
}

METAL = {
    'stone':  ((0.36, 0.42, 0.36), 0.35),      # polished greenstone
    'bronze': ((0.66, 0.48, 0.22), 0.30),
    'iron':   ((0.44, 0.44, 0.46), 0.40),
    'steel':  ((0.62, 0.64, 0.68), 0.28),
}


def _mats(kit):
    m = {}
    m['hide_l'] = bb.tex_mat('vg_cloth_%s' % (kit['cloth'],), 'sooty', kit['cloth'])
    m['hide_d'] = bb.tex_mat('vg_cloth2_%s' % (kit['cloth2'],), 'sooty', kit['cloth2'])
    m['fur'] = bb.tex_mat('vg_fur_%s' % (kit['cloth2'],), 'thatch',
                          _dim(kit['cloth2'], 0.85))
    m['legging'] = bb.tex_mat('vg_leg_%s' % (kit['trews'],), 'sooty', kit['trews'])
    m['shoe'] = bb.tex_mat('vg_shoe_%s' % (kit['shoe'],), 'sooty', kit['shoe'])
    m['sole'] = bb.tex_mat('vg_sole_%s' % (kit['shoe'],), 'sooty', _dim(kit['shoe'], 0.7))
    m['belt'] = bb.mat('vg_belt_%s' % (kit['shoe'],), _dim(kit['shoe'], 0.85), 0.8)
    m['skin'] = bb.mat('vg_skin', (0.84, 0.63, 0.45), 0.85)
    m['hair'] = bb.mat('vg_hair', (0.22, 0.15, 0.11), 0.9)
    m['grass'] = bb.tex_mat('vg_accent_%s' % (kit['accent'],), 'thatch', kit['accent'])
    m['haft'] = bb.mat('vg_haft', (0.58, 0.44, 0.26), 0.88)   # plain: a wood
    #                                                           texture on a 4 cm
    #                                                           shaft is a barber pole
    m['antler'] = bb.mat('vg_antler', (0.80, 0.74, 0.58), 0.7)
    rgb, rough = METAL[kit['metal']]
    m['blade'] = bb.mat('vg_blade_%s' % kit['metal'], rgb, rough)
    m['sinew'] = bb.mat('vg_sinew', (0.72, 0.66, 0.50), 0.9)
    return m


def _dim(rgb, f):
    return (rgb[0] * f, rgb[1] * f, rgb[2] * f)


# ---------------------------------------------------------------------------
# the parts that change with the age
# ---------------------------------------------------------------------------
def _shoe(ankle, fw, lat, up, M, style):
    """A lasted shoe, cut to the age.

    Built the way a shoe is: a last that swells at the ball of the foot,
    narrows at the waist, rounds off over the toes and turns up slightly at the
    tip, with a separate sole under it.
    """
    long = {'hide': 0.135, 'turnshoe': 0.145, 'buckle': 0.138}[style]
    heel = ankle - fw * 0.055 + up * 0.040
    waist = ankle + fw * 0.020 + up * 0.034
    ballp = ankle + fw * 0.078 + up * 0.031
    toe = ankle + fw * long + up * (0.034 if style != 'turnshoe' else 0.030)
    pts = [heel, waist, ballp, toe]
    if style == 'turnshoe':                       # slimmer, and it comes to a point
        rad = [(0.033, 0.037), (0.034, 0.030), (0.041, 0.028), (0.021, 0.016)]
    elif style == 'buckle':
        rad = [(0.035, 0.038), (0.036, 0.031), (0.044, 0.029), (0.030, 0.021)]
    else:
        rad = [(0.036, 0.040), (0.038, 0.033), (0.046, 0.030), (0.033, 0.022)]
    tube('shoe', pts, rad, M['shoe'], lat)
    sole_pts = [p - up * 0.030 for p in pts]
    sole_rad = [(r[0] * 1.05, 0.010) for r in rad]
    tube('sole', sole_pts, sole_rad, M['sole'], lat)
    ball('heelcap', heel - fw * 0.008, 0.037, 0.041, 0.033, M['sole'], lat, up)
    if style == 'hide':                           # bast netting drawn over the instep
        tube('collar', [ankle + up * 0.062, ankle + up * 0.090],
             [(0.041, 0.036), (0.043, 0.038)], M['hide_d'], lat, round0=False)
        for k in range(3):
            c = ankle + fw * (0.010 + k * 0.038) + up * (0.052 - k * 0.008)
            tube('lace', [c - lat * 0.040, c + up * 0.010, c + lat * 0.040],
                 [0.0045, 0.0055, 0.0045], M['grass'], fw, seg=7)
    elif style == 'buckle':                       # a heel, and a buckle on the strap
        tube('heelblock', [heel - up * 0.030, heel - up * 0.058],
             [(0.030, 0.030), (0.028, 0.028)], M['sole'], lat, round0=False)
        c = ankle + fw * 0.020 + up * 0.052
        tube('strap', [c - lat * 0.040, c + up * 0.008, c + lat * 0.040],
             [0.008, 0.009, 0.008], M['shoe'], fw, seg=7)
        ball('buckle', c + up * 0.012, 0.012, 0.008, 0.010, M['blade'], fw, lat)


def _legs(hip, feet, dip, sit, P, fw, lat, up, M, kit, ride=0.0):
    """Leggings, bare legs, trousers, leg wraps, hose or breeches."""
    style = kit['legs']
    if ride:
        # astride: the thigh goes forward and out over the barrel, the shin
        # drops down the flank, the foot rests in the stirrup
        skin = M['skin'] if style == 'bare' else M['legging']
        for sgn in (1, -1):
            h = hip + lat * (sgn * 0.10) - up * 0.02
            knee = h + fw * 0.30 + lat * (sgn * 0.13) - up * 0.10
            ankle = knee + fw * 0.02 + lat * (sgn * 0.02) - up * 0.40
            tube('thigh', [h, h.lerp(knee, 0.5), knee],
                 [(0.084, 0.088), (0.078, 0.082), (0.058, 0.060)], skin, lat)
            tube('shin', [knee, knee.lerp(ankle, 0.6), ankle],
                 [(0.056, 0.058), (0.044, 0.046), (0.032, 0.034)], skin, lat)
            _shoe(ankle, fw, lat, up, M, kit['foot'])
            tube('stirrup', [ankle - up * 0.045 - lat * 0.045 * sgn,
                             ankle - up * 0.070,
                             ankle - up * 0.045 + lat * 0.045 * sgn],
                 [0.008, 0.010, 0.008], M['blade'], fw, seg=7)
        return
    skin = M['skin'] if style == 'bare' else M['legging']
    for sgn, fo, lift in feet:
        ankle = P(fo, 0.075 + lift, sgn * 0.10)
        if sit:
            knee = P(fo * 0.55, hip.z + 0.20, sgn * 0.125)
        else:
            knee = P(fo * 0.45 + lift * 0.35, 0.48 - dip * 0.6 + lift * 0.45, sgn * 0.105)
        h = hip + lat * (sgn * 0.10) - up * 0.03
        if style == 'breeches':
            # baggy to just below the knee, stockings from there down
            tube('breech', [h, h.lerp(knee, 0.45), knee, knee - up * 0.055],
                 [(0.088, 0.092), (0.090, 0.094), (0.070, 0.072), (0.052, 0.054)],
                 M['legging'], lat)
            tube('stocking', [knee - up * 0.050, knee.lerp(ankle, 0.55), ankle],
                 [(0.049, 0.051), (0.041, 0.043), (0.031, 0.033)], M['grass'], lat,
                 round0=False)
        else:
            tube('thigh', [h, h.lerp(knee, 0.45), knee],
                 [(0.080, 0.084), (0.076, 0.079), (0.058, 0.060)], skin, lat)
            tube('shin', [knee, knee.lerp(ankle, 0.35), knee.lerp(ankle, 0.75), ankle],
                 [(0.057, 0.059), (0.055, 0.058), (0.040, 0.042), (0.031, 0.033)],
                 skin, lat)
        if style == 'leggings':                   # goat-hide leggings on garters
            tube('garter', [knee + up * 0.020, knee + up * 0.044],
                 [(0.062, 0.064), (0.060, 0.062)], M['grass'], lat,
                 round0=False, round1=False)
        elif style == 'wraps':                    # winingas, spiralled up the shin
            for k in range(5):
                t = 0.10 + k * 0.19
                c = knee.lerp(ankle, t)
                r = 0.056 - 0.024 * t
                tube('wrap', [c + up * 0.004, c - up * 0.010],
                     [(r + 0.006, r + 0.006), (r + 0.005, r + 0.005)], M['grass'], lat,
                     round0=False, round1=False)
        _shoe(ankle, fw, lat, up, M, kit['foot'])


def _headwear(head, spine, fw, lat, M, team, kit):
    """Fur cap, piled wool cap, bare head, hood, coif, flat cap or round hat."""
    up = spine
    style = kit['head']
    if style == 'furcap':
        ball('cap', head + up * 0.068, 0.081, 0.078, 0.054, M['fur'], fw, lat)
        tube('capband', [head + up * 0.052, head + up * 0.070],
             [(0.081, 0.078), (0.080, 0.077)], team, fw, round0=False, round1=False)
        tube('chinstrap', [head + lat * 0.068 + up * 0.020,
                           head - up * 0.088 + fw * 0.024,
                           head - lat * 0.068 + up * 0.020],
             [0.006, 0.007, 0.006], M['belt'], fw, seg=8)
    elif style == 'pilecap':                      # thick, shaggy, standing tall
        tube('cap', [head + up * 0.046, head + up * 0.085, head + up * 0.120],
             [(0.084, 0.081), (0.083, 0.080), (0.070, 0.068)], M['fur'], fw)
        tube('capband', [head + up * 0.044, head + up * 0.062],
             [(0.086, 0.083), (0.085, 0.082)], team, fw, round0=False, round1=False)
    elif style == 'hood' or style == 'liripipe':
        # a cowl over the head that falls onto the shoulders
        back = -fw * 0.032
        tube('hood', [head + up * 0.086 + back, head + up * 0.020 + back,
                      head - up * 0.070 + back, head - up * 0.150 + back],
             [(0.058, 0.056), (0.090, 0.088), (0.106, 0.102), (0.132, 0.120)],
             M['hide_d'], fw, round1=False)
        tube('brim', [head + fw * 0.030 + up * 0.030 + lat * 0.070,
                      head + fw * 0.080 + up * 0.036,
                      head + fw * 0.030 + up * 0.030 - lat * 0.070],
             [0.014, 0.017, 0.014], team, up, seg=9)
        if style == 'liripipe':                   # the tail down the back
            tube('tail', [head - fw * 0.070 + up * 0.030,
                          head - fw * 0.120 - up * 0.060,
                          head - fw * 0.110 - up * 0.190],
                 [0.024, 0.019, 0.010], M['hide_d'], lat, seg=9)
    elif style == 'coif':                         # close linen cap, tied under the chin
        ball('coif', head - fw * 0.014 + up * 0.014, 0.080, 0.084, 0.090,
             M['grass'], fw, lat)
        tube('coiftie', [head + lat * 0.070 + up * 0.010,
                         head - up * 0.090 + fw * 0.026,
                         head - lat * 0.070 + up * 0.010],
             [0.007, 0.008, 0.007], team, fw, seg=8)
    elif style == 'flatcap':
        tube('capcrown', [head + up * 0.058, head + up * 0.086],
             [(0.086, 0.083), (0.092, 0.088)], M['hide_d'], fw)
        tube('capbrim', [head + up * 0.056, head + up * 0.066],
             [(0.112, 0.108), (0.108, 0.104)], team, fw, round0=False, round1=False)
    elif style == 'roundhat':
        tube('hatcrown', [head + up * 0.056, head + up * 0.130],
             [(0.078, 0.075), (0.076, 0.073)], M['hide_d'], fw)
        tube('hatbrim', [head + up * 0.052, head + up * 0.062],
             [(0.138, 0.132), (0.134, 0.128)], M['hide_d'], fw,
             round0=False, round1=False)
        tube('hatband', [head + up * 0.062, head + up * 0.080],
             [(0.080, 0.077), (0.079, 0.076)], team, fw, round0=False, round1=False)
    else:                                          # bare-headed: a band instead
        tube('headband', [head + up * 0.028, head + up * 0.048],
             [(0.080, 0.077), (0.079, 0.076)], team, fw, round0=False, round1=False)


def _hand(wrist, reach, lat, up, M, sgn, grip_axis):
    """A hand: palm, curled fingers, thumb. Not a cube."""
    ax = reach.normalized() if reach.length > 1e-5 else lat.copy()
    side = ax.cross(up).normalized() if abs(ax.dot(up)) < 0.95 else lat.copy()
    knuck = wrist + ax * 0.062
    tube('palm', [wrist, wrist + ax * 0.030, knuck],
         [(0.024, 0.017), (0.028, 0.019), (0.029, 0.019)], M['skin'], side)
    if grip_axis is not None:
        # fingers closed round the shaft: a short arc, not four sticks, which
        # at this size would only read as fringe
        g = grip_axis.normalized()
        curl = ax.cross(g).normalized() if abs(ax.dot(g)) < 0.95 else side
        f0 = knuck + ax * 0.006
        f1 = f0 - g * 0.020 - ax * 0.006
        f2 = f0 - g * 0.030 - ax * 0.030
        tube('fingers', [f0, f1, f2], [(0.026, 0.017), (0.024, 0.016), (0.019, 0.014)],
             M['skin'], curl)
        thumb0 = wrist + ax * 0.026 + g * 0.020
        tube('thumb', [thumb0, thumb0 + ax * 0.028 + g * 0.012],
             [0.013, 0.010], M['skin'], side)
    else:
        f0 = knuck
        tube('fingers', [f0, f0 + ax * 0.022 - up * 0.014, f0 + ax * 0.026 - up * 0.034],
             [(0.027, 0.018), (0.024, 0.017), (0.017, 0.013)], M['skin'], side)
        tube('thumb', [wrist + ax * 0.028 + side * 0.018 * sgn,
                       wrist + ax * 0.050 + side * 0.022 * sgn],
             [0.013, 0.010], M['skin'], up)


# Ring profiles for the garment loft, hem to neck. A person tapers at the
# waist and is far wider than deep, so every ring is an ellipse and none of
# them is the same size -- that is the whole difference between a torso and a
# crate. The last two rings are the slope of the shoulders into the neck;
# without them the tube closes with a hemisphere as wide as itself, and that
# dome swallows the head.
GARMENT = {
    'hide':    [(0.172, 0.125), (0.152, 0.112), (0.142, 0.104), (0.163, 0.118),
                (0.178, 0.118), (0.168, 0.110), (0.112, 0.088), (0.058, 0.050)],
    'tunic':   [(0.150, 0.112), (0.146, 0.108), (0.138, 0.101), (0.158, 0.115),
                (0.174, 0.116), (0.164, 0.108), (0.110, 0.086), (0.058, 0.050)],
    'cotte':   [(0.178, 0.131), (0.152, 0.113), (0.134, 0.098), (0.156, 0.113),
                (0.176, 0.117), (0.166, 0.109), (0.111, 0.087), (0.058, 0.050)],
    'doublet': [(0.146, 0.108), (0.140, 0.104), (0.128, 0.094), (0.152, 0.110),
                (0.172, 0.115), (0.162, 0.107), (0.108, 0.085), (0.058, 0.050)],
    'smock':   [(0.192, 0.142), (0.168, 0.124), (0.156, 0.115), (0.168, 0.122),
                (0.182, 0.121), (0.170, 0.112), (0.112, 0.088), (0.058, 0.050)],
    'kilt':    [(0.148, 0.110), (0.138, 0.103), (0.126, 0.093), (0.148, 0.109),
                (0.170, 0.114), (0.160, 0.106), (0.106, 0.084), (0.058, 0.050)],
}

CUR_KIT = KITS[0]          # which age the tools belong to, set per figure
CUR_POSE = {}              # the weapon builders read the draw from it
# (armour, helmet, shield) -- blender_soldiers plugs these in
SOLDIER_HOOKS = None


def build_villager(pose, fw, M, team, kit=None):
    """One posed figure, standing at the origin and facing `fw`."""
    global CUR_KIT, CUR_POSE
    kit = kit or KITS[0]
    CUR_KIT = kit
    CUR_POSE = pose
    lat = Vector((-fw.y, fw.x, 0.0))
    up = Vector((0.0, 0.0, 1.0))

    def P(f, z, s=0.0):
        return fw * f + up * z + lat * s

    lean = math.radians(pose['lean'])
    dip = pose['knee'] * 0.22                        # knees give under the stroke
    sit = pose.get('sit', 0.0)

    hipz = pose.get('hipz') or ((0.92 - dip) * (1 - sit) + 0.33 * sit)
    hip = P(pose.get('hf', 0.0), hipz)
    spine = (up * math.cos(lean) + fw * math.sin(lean)).normalized()
    sho = hip + spine * 0.46
    neck = hip + spine * 0.52

    # Feet come from the pose, so the same body serves a planted chopping
    # stance, a walk cycle and a man sitting on the ground with his knees up.
    feet = ((1, pose.get('fa', -0.17), pose.get('la', 0.0)),
            (-1, pose.get('fb', 0.15), pose.get('lb', 0.0)))
    _legs(hip, feet, dip, sit, P, fw, lat, up, M, kit, pose.get('ride', 0.0))

    # --- the garment --------------------------------------------------------
    hem = hip + spine * kit['hem']
    body = [hem, hip - spine * 0.06, hip + spine * 0.10, hip + spine * 0.28,
            sho - spine * 0.03, sho + spine * 0.030,
            sho + spine * 0.058, sho + spine * 0.082]
    rad = GARMENT[kit['garment']]
    bare = kit['garment'] == 'kilt'
    # round1 is off: a rounded cap on the last ring is a dome as wide as the
    # ring, and the one on the shoulders had the head inside it.
    tube('torso', body, rad, M['skin'] if bare else M['hide_l'], lat,
         round0=False, round1=False)
    if bare:
        # Borum Eshoej: a woollen kilt from the belt to mid-thigh, and a cloak
        # thrown over one shoulder -- the chest is bare
        tube('kilt', [hem - spine * 0.02, hem + spine * 0.06, hip + spine * 0.02,
                      hip + spine * 0.10],
             [(0.176, 0.130), (0.168, 0.124), (0.152, 0.113), (0.142, 0.106)],
             M['hide_l'], lat, round0=False, round1=False)
    else:
        tube('hem', [hem - spine * 0.012, hem + spine * 0.022],
             [(rad[0][0] * 1.02, rad[0][1] * 1.02), rad[0]], M['hide_d'], lat,
             round0=False, round1=False)

    FRONT, BACK = -math.pi / 2, math.pi / 2
    # On a ring whose axis is the spine and whose hint is `lat`, the frame comes
    # out as u = lat, v = -fw: the front of the body is at -pi/2. Getting that
    # wrong is how the player-colour band ended up on his hip.
    if kit.get('panels'):
        # a coat sewn from light and dark hides, curving with the body instead
        # of stuck on flat
        for centre in (FRONT - 0.62, FRONT + 0.62, BACK - 0.62, BACK + 0.62):
            patch('panel', body, rad, M['hide_d'], lat, centre - 0.20, centre + 0.20,
                  lift=0.004)

    collar = kit['collar']
    tube('neck', [neck - spine * 0.030, neck + spine * 0.160],
         [(0.056, 0.051), (0.047, 0.044)], M['skin'], lat, round0=False, round1=False)
    if collar == 'fur':
        tube('collar', [neck + spine * 0.030, neck + spine * 0.088],
             [(0.088, 0.076), (0.070, 0.062)], M['fur'], lat, round0=False, round1=False)
    elif collar == 'cloak':
        patch('cloak', body, rad, M['hide_d'], lat, BACK - 0.30, BACK + 2.79, lift=0.006)
        ball('brooch', sho + lat * 0.120 + spine * 0.020, 0.020, 0.020, 0.016,
             M['blade'], fw, spine)
    elif collar == 'boat':
        tube('collar', [neck + spine * 0.020, neck + spine * 0.052],
             [(0.086, 0.074), (0.076, 0.066)], M['hide_d'], lat,
             round0=False, round1=False)
    else:
        tube('collar', [neck + spine * 0.024, neck + spine * 0.060],
             [(0.078, 0.068), (0.068, 0.060)], M['hide_d'], lat,
             round0=False, round1=False)

    if not bare:
        for sgn in (1, -1):                          # shoulder caps over the sleeves
            s0 = sho + lat * (sgn * 0.115) + spine * 0.010
            tube('shoulder', [s0, s0 + lat * (sgn * 0.075) - spine * 0.030],
                 [(0.075, 0.070), (0.058, 0.055)], M['hide_d'], spine)

    if SOLDIER_HOOKS and kit.get('armour'):
        SOLDIER_HOOKS[0](hip, sho, spine, fw, lat, body, rad, M, kit)

    # --- belt, pouch and the band that carries the player colour ------------
    tube('belt', [hip + spine * 0.045, hip + spine * 0.085],
         [(rad[2][0] * 1.06, rad[2][1] * 1.06), (rad[2][0] * 1.05, rad[2][1] * 1.05)],
         M['belt'], lat, round0=False, round1=False)
    pouch = hip + fw * 0.105 + lat * 0.080 - spine * 0.020
    tube('pouch', [pouch + spine * 0.045, pouch, pouch - spine * 0.045],
         [(0.030, 0.020), (0.046, 0.030), (0.038, 0.026)], M['hide_d'], lat)
    patch('sash', body, rad, team, lat, FRONT - 0.19, FRONT + 0.19, lift=0.013)

    _head(neck + spine * 0.200, spine, fw, lat, M, team, kit)
    if SOLDIER_HOOKS and kit.get('helm'):
        SOLDIER_HOOKS[1](neck + spine * 0.200, spine, fw, lat, M, team, kit)

    # --- tool and arms ------------------------------------------------------
    grip = P(pose['gf'], pose['gz'] - dip * (1 - sit))
    a = math.radians(pose['haft'])
    hd = (fw * math.cos(a) + up * math.sin(a)).normalized()
    tool = pose.get('tool')
    if tool:
        TOOLS[tool](grip, hd, lat, M)
    if pose.get('basket'):
        _basket(hip + lat * -0.20 - fw * 0.04 - spine * 0.10, fw, lat, up, M)

    sleeve = M['skin'] if bare else M['hide_d']
    hands = pose.get('hands', 2)
    swing = pose.get('arm', 0.0)
    if hands >= 1:
        holds = ((1, 0.035), (-1, -0.055)) if hands == 2 else ((1, 0.035),)
        for sgn, along in holds:
            wrist = grip + hd * along + lat * (sgn * 0.045) - hd * 0.055
            _arm(sho + lat * (sgn * 0.150), wrist, sgn, fw, lat, up, hd, M, sleeve)
    if hands < 2:                                    # the free arm
        for sgn in ((-1,) if hands == 1 else (1, -1)):
            if pose.get('ofz'):                      # a pose can aim it: the
                wrist = P(pose['ofx'], pose['ofz'], sgn * 0.17)   # shield arm
            else:                                    # otherwise it just swings
                wrist = (sho + lat * (sgn * 0.105) - up * 0.40
                         + fw * (swing * sgn) + fw * pose.get('freehand', 0.0))
            _arm(sho + lat * (sgn * 0.150), wrist, sgn, fw, lat, up, None, M, sleeve)
            if SOLDIER_HOOKS and kit.get('shield') and sgn == -1:
                SOLDIER_HOOKS[2](wrist, fw, lat, up, M, team, kit['shield'])


def _arm(shoulder, wrist, sgn, fw, lat, up, hd, M, sleeve):
    bend = (fw * -0.35 + lat * (sgn * 0.55) - up * 0.25).normalized()
    el = ik(shoulder, wrist, UPPER, FORE, bend)
    tube('uparm', [shoulder, shoulder.lerp(el, 0.45), el],
         [(0.058, 0.060), (0.053, 0.055), (0.040, 0.042)], sleeve, lat, round0=False)
    tube('forearm', [el, el.lerp(wrist, 0.35), wrist],
         [(0.043, 0.045), (0.040, 0.042), (0.027, 0.029)], M['skin'], lat, round0=False)
    _hand(wrist, wrist - el, lat, up, M, sgn, hd)


def _head(head, spine, fw, lat, M, team, kit):
    """Cranium, brow, cheeks, jaw and nose -- lofted, not stacked.

    The parts have to be nested, not merely placed: a hair ball the same size
    as the skull swallows the whole head, and a cap on top of that swallows the
    hair. The skull sets the size, the hair is a smaller ball pushed back
    behind the face, and the headwear sits on the crown and nothing else.
    """
    up = spine
    ball('cranium', head + up * 0.012, 0.076, 0.073, 0.086, M['skin'], fw, lat)
    tube('face', [head + up * 0.052 + fw * 0.010, head + fw * 0.020,
                  head - up * 0.046 + fw * 0.028, head - up * 0.082 + fw * 0.020],
         [(0.058, 0.066), (0.064, 0.072), (0.050, 0.056), (0.031, 0.035)],
         M['skin'], lat, round0=False)
    tube('brow', [head + fw * 0.030 + up * 0.040 + lat * 0.058,
                  head + fw * 0.056 + up * 0.044,
                  head + fw * 0.030 + up * 0.040 - lat * 0.058],
         [0.013, 0.016, 0.013], M['skin'], up, seg=9)
    tube('nose', [head + fw * 0.052 + up * 0.016, head + fw * 0.078 - up * 0.006,
                  head + fw * 0.070 - up * 0.026],
         [(0.013, 0.012), (0.012, 0.012), (0.014, 0.010)], M['skin'], lat, seg=9)
    for s_ in (1, -1):
        ball('ear', head + lat * (0.071 * s_) - fw * 0.008, 0.009, 0.019, 0.025,
             M['skin'], fw, up)
    if kit['metal'] in ('stone', 'bronze', 'iron'):   # clean-shaven comes later
        tube('beard', [head - up * 0.028 + fw * 0.030 + lat * 0.052,
                       head - up * 0.070 + fw * 0.042,
                       head - up * 0.028 + fw * 0.030 - lat * 0.052],
             [(0.024, 0.028), (0.034, 0.040), (0.024, 0.028)], M['hair'], up, seg=10)
    ball('hair', head - fw * 0.048 - up * 0.004, 0.058, 0.070, 0.074, M['hair'], fw, lat)
    _headwear(head, spine, fw, lat, M, team, kit)


# ---------------------------------------------------------------------------
# tools -- each one is what this age actually had
# ---------------------------------------------------------------------------
def _axe(grip, hd, lat, M):
    """The axe of the age.

    Stone: a polished blade wedged in an antler sleeve, which is the shock
    absorber that keeps it from shattering. Bronze: a flanged palstave, cast in
    one piece and seated in a knee-shafted haft. Iron and after: a socketed
    head the haft passes through, on a longer handle -- the reason later ages
    can swing an axe at all.
    """
    metal = CUR_KIT['metal']
    reach = HAFT if metal == 'stone' else HAFT + 0.10
    butt, tip = grip - hd * 0.13, grip + hd * (reach - 0.13)
    tube('haft', [butt, butt.lerp(tip, 0.5), tip],
         [(0.021, 0.019), (0.019, 0.017), (0.017, 0.016)], M['haft'], lat, seg=10)
    if metal == 'stone':
        sleeve = tip - hd * 0.075
        tube('sleeve', [sleeve - hd * 0.01, tip + hd * 0.012],
             [(0.037, 0.033), (0.031, 0.028)], M['antler'], lat, seg=10)
        tube('binding', [sleeve - hd * 0.014, sleeve + hd * 0.030],
             [(0.039, 0.035), (0.038, 0.034)], M['sinew'], lat, seg=10,
             round0=False, round1=False)
        tube('blade', [tip - hd * 0.010, tip + hd * 0.045, tip + hd * 0.105],
             [(0.017, 0.036), (0.015, 0.056), (0.005, 0.062)], M['blade'], lat, seg=9)
    elif metal == 'bronze':
        tube('blade', [tip - hd * 0.055, tip + hd * 0.030, tip + hd * 0.092],
             [(0.020, 0.030), (0.014, 0.048), (0.004, 0.056)], M['blade'], lat, seg=9)
        tube('flange', [tip - hd * 0.058, tip - hd * 0.010],
             [(0.026, 0.034), (0.022, 0.038)], M['blade'], lat, seg=9,
             round0=False, round1=False)
    else:
        tube('eye', [tip - hd * 0.030, tip + hd * 0.030],
             [(0.030, 0.034), (0.028, 0.036)], M['blade'], lat, seg=10)
        tube('blade', [tip + hd * 0.020, tip + hd * 0.070, tip + hd * 0.120],
             [(0.014, 0.042), (0.011, 0.060), (0.004, 0.070)], M['blade'], lat, seg=9)
        tube('poll', [tip - hd * 0.032, tip - hd * 0.070],
             [(0.026, 0.030), (0.022, 0.026)], M['blade'], lat, seg=9)


def _pick(grip, hd, lat, M):
    """Stone age: a shed red-deer antler with all but one tine left on -- the
    tool that actually cut the chalk at Grime's Graves, not a miniature steel
    pickaxe. From bronze on: a metal head on a crossed haft, two points."""
    perp = hd.cross(lat).normalized()
    if CUR_KIT['metal'] == 'stone':
        beam0, beam1 = grip - hd * 0.16, grip + hd * 0.30
        tube('beam', [beam0, beam0.lerp(beam1, 0.5), beam1],
             [(0.030, 0.028), (0.025, 0.024), (0.022, 0.021)], M['antler'], lat, seg=10)
        tube('tine', [beam1, beam1 + hd * 0.095 - perp * 0.045,
                      beam1 + hd * 0.165 - perp * 0.115,
                      beam1 + hd * 0.200 - perp * 0.195],
             [(0.021, 0.020), (0.018, 0.017), (0.013, 0.012), (0.005, 0.005)],
             M['antler'], lat, seg=9)
        return
    butt, tip = grip - hd * 0.18, grip + hd * 0.46
    tube('haft', [butt, butt.lerp(tip, 0.5), tip],
         [(0.021, 0.019), (0.019, 0.018), (0.018, 0.017)], M['haft'], lat, seg=10)
    tube('head', [tip + perp * 0.020 - hd * 0.150, tip + hd * 0.010,
                  tip + perp * 0.020 + hd * 0.170],
         [(0.006, 0.006), (0.026, 0.026), (0.006, 0.006)], M['blade'], perp, seg=9)


def _hoe(grip, hd, lat, M):
    """Hand tillage: a stone adze blade lashed across the end of the haft."""
    butt, tip = grip - hd * 0.20, grip + hd * 0.46
    tube('haft', [butt, butt.lerp(tip, 0.5), tip],
         [(0.021, 0.019), (0.019, 0.018), (0.018, 0.017)], M['haft'], lat, seg=10)
    perp = hd.cross(lat).normalized()
    tube('adze', [tip + hd * 0.015, tip + hd * 0.02 - perp * 0.055,
                  tip + hd * 0.015 - perp * 0.110],
         [(0.044, 0.020), (0.048, 0.018), (0.040, 0.008)], M['blade'], hd, seg=9)
    lash = M['sinew'] if CUR_KIT['metal'] == 'stone' else M['blade']
    tube('lash', [tip - hd * 0.055, tip + hd * 0.030],
         [(0.030, 0.028), (0.029, 0.027)], lash, lat, seg=10,
         round0=False, round1=False)


def _spear(grip, hd, lat, M):
    """Flint point bound into a split shaft with sinew and birch tar."""
    butt, tip = grip - hd * 0.55, grip + hd * 1.20
    tube('shaft', [butt, butt.lerp(tip, 0.5), tip],
         [(0.015, 0.015), (0.016, 0.016), (0.013, 0.013)], M['haft'], lat, seg=9)
    tube('point', [tip, tip + hd * 0.050, tip + hd * 0.098],
         [(0.008, 0.019), (0.007, 0.017), (0.003, 0.004)], M['blade'], lat, seg=8)
    bind = M['sinew'] if CUR_KIT['metal'] == 'stone' else M['blade']
    tube('bind', [tip - hd * 0.045, tip + hd * 0.008],
         [(0.021, 0.021), (0.019, 0.019)], bind, lat, seg=9,
         round0=False, round1=False)


def _maul(grip, hd, lat, M):
    """A wooden mallet for driving stakes -- what building is, before nails."""
    butt, tip = grip - hd * 0.14, grip + hd * 0.34
    tube('haft', [butt, butt.lerp(tip, 0.6), tip],
         [(0.021, 0.019), (0.019, 0.018), (0.018, 0.017)], M['haft'], lat, seg=10)
    tube('head', [tip - lat * 0.080, tip, tip + lat * 0.080],
         [(0.046, 0.046), (0.054, 0.054), (0.046, 0.046)], M['haft'], hd, seg=11)


def _saw(grip, hd, lat, M):
    """A hand saw. In the stone age that is not a metal blade but a row of
    small flint teeth bedded in birch tar along the underside of a wooden
    back -- the composite tool the microlith finds actually document, made the
    same way as a sickle and used the same way, drawn rather than pushed.
    From bronze on the whole blade is metal and the teeth are cut into it."""
    perp = hd.cross(lat).normalized()
    butt, tip = grip - hd * 0.05, grip + hd * 0.56
    mid = (butt + tip) * 0.5
    L = (tip - butt).length * 0.5
    # the grip: a shaped wooden handle behind the hand, so the tool has a butt
    tube('sawgrip', [butt - hd * 0.115, butt - hd * 0.030, butt + hd * 0.020],
         [(0.020, 0.019), (0.026, 0.024), (0.022, 0.021)], M['haft'], lat, seg=9)
    if CUR_KIT['metal'] == 'stone':
        # wooden back, teeth strip under it, and the teeth themselves
        # dark back, pale teeth: at nine pixels long the tool only reads
        # at all because those two tones sit against each other
        back = bb.mat('vg_sawback', (0.31, 0.22, 0.13), 0.88)
        bb.obox('sawback', mid + perp * 0.046, hd * L, lat * 0.010,
                perp * 0.038, back)
        bb.obox('sawhorn', butt + hd * 0.03 + perp * 0.075, hd * 0.035,
                lat * 0.012, perp * 0.032, back)
        bb.obox('sawtar', mid + perp * 0.005, hd * L, lat * 0.008,
                perp * 0.013, M['sinew'])
        n = 13
        for k in range(n):
            u = (k + 0.5) / n
            bb.obox('sawtooth', butt.lerp(tip, u) - perp * 0.014,
                    hd * (L / n * 0.60), lat * 0.008, perp * 0.018,
                    M['blade'])
    else:
        bb.obox('sawblade', mid + perp * 0.012, hd * L, lat * 0.004, perp * 0.030,
                M['blade'])
        n = 14
        for k in range(n):
            u = (k + 0.5) / n
            bb.obox('sawtooth', butt.lerp(tip, u) - perp * 0.020,
                    hd * (L / n * 0.5), lat * 0.004, perp * 0.010, M['blade'])


def _quill(grip, hd, lat, M):
    """A cut goose quill. The shaft alone is two pixels of nothing, so
    the vane carries it: a pale blade up the back of the pen, held against a
    dark sleeve."""
    perp = hd.cross(lat).normalized()
    nib, top = grip + hd * 0.055, grip - hd * 0.285
    tube('quillshaft', [nib, grip, top],
         [(0.0035, 0.0035), (0.006, 0.006), (0.0075, 0.0075)], M['antler'],
         lat, seg=7)
    a, b = grip.lerp(top, 0.28), grip.lerp(top, 0.98)
    bb.obox('quillvane', (a + b) * 0.5, (b - a) * 0.5, lat * 0.004,
            perp * 0.036, M['antler'])
    bb.obox('quillnib', nib, hd * 0.016, lat * 0.004, perp * 0.007, M['blade'])


def _basket(pos, fw, lat, up, M):
    """A bast basket on the hip, for what the hands pick."""
    tube('basket', [pos - up * 0.085, pos, pos + up * 0.090],
         [(0.082, 0.070), (0.100, 0.084), (0.115, 0.096)], M['grass'], fw,
         seg=12, round1=False)
    tube('rim', [pos + up * 0.086, pos + up * 0.100],
         [(0.119, 0.100), (0.117, 0.098)], M['haft'], fw, seg=12,
         round0=False, round1=False)
    tube('strap', [pos + lat * 0.070 + up * 0.090, pos + up * 0.300,
                   pos - lat * 0.070 + up * 0.090],
         [0.009, 0.011, 0.009], M['grass'], fw, seg=8)


TOOLS = {'axe': _axe, 'pick': _pick, 'hoe': _hoe, 'spear': _spear,
         'maul': _maul, 'saw': _saw, 'quill': _quill}


def _new_objects(fn):
    before = set(bpy.data.objects)
    fn()
    return [o for o in bpy.data.objects if o not in before]


def _bbox(objs):
    """Screen-space extent of a set of objects, in sprite pixels."""
    mnx = mny = 1e9
    mxx = mxy = -1e9
    for o in objs:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        for c in o.bound_box:
            p = mw @ Vector(c)
            x = p.dot(RIGHT) * PX_PER_M
            y = -p.dot(UPV) * PX_PER_M
            mnx = min(mnx, x); mxx = max(mxx, x)
            mny = min(mny, y); mxy = max(mxy, y)
    return mnx, mny, mxx, mxy


def render_sheet(name, poses, frames, out_dir, kit=None, dry=False, builder=None,
                 facings=FACINGS_2, team=True):
    """Lay every frame out as a grid and shoot the lot in one pass.

    `team` off skips the second, team-mask pass entirely. Only figures carry a
    player colour -- teamTint() in src/render_sprites.js is reached from
    drawVillagerSprite and nowhere else -- so for a tree the mask render is a
    second full render producing a file nothing ever opens."""
    bb.clear_scene()
    bb.setup_world()
    kit = kit or KITS[0]
    M = _mats(kit)
    make = builder or build_villager
    plain = bb.mat('vg_team_plain', (0.62, 0.30, 0.26), 0.8)

    # measure one cell across every pose, so nothing is clipped mid-swing
    mnx = mny = 1e9
    mxx = mxy = -1e9
    for f in facings:
        for k in range(frames):
            objs = _new_objects(
                lambda: make(poses(k / float(frames)), FACING[f], M, plain, kit))
            b = _bbox(objs)
            mnx = min(mnx, b[0]); mny = min(mny, b[1])
            mxx = max(mxx, b[2]); mxy = max(mxy, b[3])
            for o in objs:
                bpy.data.objects.remove(o, do_unlink=True)

    cw = int(math.ceil(mxx - mnx)) + 2 * CELL_PAD
    ch = int(math.ceil(mxy - mny)) + 2 * CELL_PAD
    ax = -mnx + CELL_PAD                             # where the origin -- the
    ay = -mny + CELL_PAD                             # feet -- sits in a cell
    sheet_w, sheet_h = cw * frames, ch * len(facings)

    if dry:
        # measuring only: the cell size is a pure function of the geometry, so
        # a manifest can be rebuilt for sheets that are already on disk
        return {'cols': frames, 'rows': len(facings), 'cw': cw, 'ch': ch, 'ss': SS,
                'ax': round(ax, 2), 'ay': round(ay, 2), 'facings': list(facings)}

    scene = bpy.context.scene
    scene.render.resolution_x = sheet_w * SS
    scene.render.resolution_y = sheet_h * SS
    scene.render.resolution_percentage = 100
    cam_data = bpy.data.cameras.new('Cam')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(sheet_w, sheet_h) / PX_PER_M
    cam = bpy.data.objects.new('Cam', cam_data)
    cam.rotation_euler = Euler((math.radians(60), 0, math.radians(45)))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (RIGHT * ((sheet_w / 2.0 - ax) / PX_PER_M)
                    + UPV * ((ay - sheet_h / 2.0) / PX_PER_M) + VIEW * 40.0)

    def lay_out(team_mat):
        made = []
        for row, f in enumerate(facings):
            for col in range(frames):
                objs = _new_objects(
                    lambda: make(poses(col / float(frames)), FACING[f], M, team_mat, kit))
                off = (RIGHT * (col * cw / PX_PER_M) - UPV * (row * ch / PX_PER_M))
                for o in objs:
                    o.location = (o.location.x + off.x, o.location.y + off.y, o.location.z + off.z)
                made += objs
        return made

    grid = lay_out(plain)
    scene.render.filepath = os.path.join(out_dir, name + '.png')
    bpy.ops.render.render(write_still=True)

    if not team:
        for o in grid:
            bpy.data.objects.remove(o, do_unlink=True)
        print('SHEET %s %dx%d (%d Frames, Zelle %dx%d, ohne Team-Pass)'
              % (name, sheet_w, sheet_h, frames, cw, ch))
        return {'cols': frames, 'rows': len(facings), 'cw': cw, 'ch': ch, 'ss': SS,
                'ax': round(ax, 2), 'ay': round(ay, 2), 'facings': list(facings)}

    # The team-colour pass: the coloured pieces glow white, everything else
    # becomes a holdout so it punches a hole instead of being painted over.
    # Without that the sash would show straight through the swinging arm.
    white = bb.mat('vg_team_mask', (1, 1, 1), 0.5, emit=8.0)
    for o in grid:
        bpy.data.objects.remove(o, do_unlink=True)
    grid = lay_out(white)
    for o in grid:
        if not o.data.materials or o.data.materials[0] is not white:
            o.is_holdout = True
    scene.render.filepath = os.path.join(out_dir, name + '_team.png')
    bpy.ops.render.render(write_still=True)

    print('SHEET %s %dx%d (%d Frames, Zelle %dx%d)' % (name, sheet_w, sheet_h, frames, cw, ch))
    # The file stays at the supersampled size and the client scales each cell
    # down as it draws it -- the browser's own filtering is better than
    # anything worth writing here, and `ss` is what keeps the two in step.
    return {'cols': frames, 'rows': len(facings), 'cw': cw, 'ch': ch, 'ss': SS,
            'ax': round(ax, 2), 'ay': round(ay, 2), 'facings': list(facings)}


def main():
    args = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
            if not a.startswith('-')]
    dry = '--manifest-only' in sys.argv
    ages = [int(a) for a in args if a.isdigit()] or sorted(KITS)
    moves = [a for a in args if not a.isdigit()] or list(MOVES)

    os.makedirs(OUT_DIR, exist_ok=True)
    info = {'villager': {}}
    for age in ages:
        per = {}
        for action in moves:
            _k, _t, _h, frames, period = MOVES[action]
            sheet = 'villager_a%d_%s' % (age, action)
            entry = render_sheet(sheet, poser(action), frames, OUT_DIR, KITS[age], dry,
                                 facings=MOVE_FACINGS.get(action, FACINGS_2))
            entry['sheet'] = sheet
            entry['period'] = period
            # Work and walking advance u.anim; standing and sitting do not, so
            # those two run off the wall clock or they would freeze on a frame.
            entry['clock'] = 'time' if action in ('stand', 'idle') else 'anim'
            per[action] = entry
        info['villager'][str(age)] = per
        print('AGE %d fertig (%d Bewegungen)' % (age, len(per)))

    mpath = os.path.join(OUT_DIR, 'manifest.json')
    if os.path.exists(mpath):
        with open(mpath, 'r', encoding='utf-8') as fh:
            prev = json.load(fh)
        # the old flat layout (villager -> move) is replaced wholesale
        if 'villager' in prev and 'chop' in prev['villager']:
            prev['villager'] = {}
        # Merge per movement, not per age: rendering a single sheet ("0 walk")
        # otherwise wrote an age whose only entry was that sheet, and the eight
        # moves that were not re-rendered vanished from the manifest.
        for k, v in info.items():
            dst = prev.setdefault(k, {})
            for age, per in v.items():
                dst.setdefault(age, {}).update(per)
        info = prev
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(info, fh, indent=1)
    print('MANIFEST %d Epochen' % len(info['villager']))


if __name__ == '__main__':
    main()
